"""Signing in. Everyone has a sign-in code (given by the admin tutor); staff can also use their e-mail.
The first time, the code alone opens "Choose your password". After 5 wrong passwords the account waits 15 minutes.
One device (internet address) may fail 20 times in 15 minutes, then it waits: nobody can try codes without end
(milestone 5, before going online)."""
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db, now_utc
from .i18n import t

bp = Blueprint("auth", __name__)
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"      # no 0/O or 1/I: easy to read out loud
MAX_FAILED, LOCK_MINUTES, MIN_PASSWORD = 5, 15, 8
DEVICE_MAX = 20                                          # failed sign-ins per device per LOCK_MINUTES


def device() -> str:
    """The visitor's internet address (online behind Vercel: the first address it forwards)."""
    if os.environ.get("VERCEL"):
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if forwarded:
            return forwarded[:64]
    return (request.remote_addr or "?")[:64]


def device_blocked(db) -> bool:
    since = (datetime.now(timezone.utc) - timedelta(minutes=LOCK_MINUTES)).isoformat()
    return (db.value("SELECT COUNT(*) FROM login_failures WHERE ip = ? AND at > ?", device(), since) or 0) >= DEVICE_MAX


def note_failure(db):
    db.insert("login_failures", {"ip": device(), "at": now_utc()})
    old = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    db.run("DELETE FROM login_failures WHERE at < ?", old)          # kept one day at most
    db.commit()


def new_code(db) -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
        if not db.value("SELECT id FROM users WHERE code = ?", code):
            return code


def login_required(*roles):
    """@login_required() = any signed-in user; @login_required("admin") = the admin tutor only."""
    def wrap(view):
        @wraps(view)
        def inner(*a, **kw):
            if not g.user:
                return redirect(url_for("auth.login", next=request.path))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*a, **kw)
        return inner
    return wrap


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def check_csrf():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400, "The form expired. Go back, refresh the page and try again.")


def find_user(db, login: str) -> dict | None:
    login = (login or "").strip()
    if "@" in login:
        return db.one("SELECT * FROM users WHERE lower(email) = ? AND role != 'student'", login.lower())
    return db.one("SELECT * FROM users WHERE code = ?", login.upper())


@bp.route("/login", methods=["GET", "POST"])
def login():
    db = get_db()
    if not db.value("SELECT id FROM users WHERE role = 'admin'"):
        return redirect(url_for("auth.setup"))
    if request.method == "POST":
        if device_blocked(db):
            flash(t("login.device_blocked", minutes=LOCK_MINUTES), "error")
            return render_template("login.html")
        user = find_user(db, request.form.get("login"))
        password = request.form.get("password", "")
        now = datetime.now(timezone.utc)
        if user and user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now:
            note_failure(db)
            flash(t("login.locked", minutes=LOCK_MINUTES), "error")
        elif user and user["active"] and not user["password_hash"] and "@" not in request.form.get("login", ""):
            session["first_time"] = user["id"]                       # the code alone: choose a password first
            return redirect(url_for("auth.first_time"))
        elif user and user["active"] and user["password_hash"] and check_password_hash(user["password_hash"], password):
            db.update("users", user["id"], {"failed": 0, "locked_until": None, "last_login": now_utc()})
            db.commit()
            session.clear()
            session["uid"] = user["id"]
            session.permanent = True
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("main.home"))
        else:
            if user:
                failed = (user["failed"] or 0) + 1
                lock = (now + timedelta(minutes=LOCK_MINUTES)).isoformat() if failed >= MAX_FAILED else None
                db.update("users", user["id"], {"failed": 0 if lock else failed, "locked_until": lock})
                db.commit()
            note_failure(db)
            flash(t("login.wrong"), "error")
    return render_template("login.html")


@bp.route("/first-time", methods=["GET", "POST"])
def first_time():
    db = get_db()
    uid = session.get("first_time")
    user = db.one("SELECT * FROM users WHERE id = ?", uid) if uid else None
    if not user or user["password_hash"]:
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        p1, p2 = request.form.get("password", ""), request.form.get("password2", "")
        if len(p1) < MIN_PASSWORD:
            flash(t("password.too_short", n=MIN_PASSWORD), "error")
        elif p1 != p2:
            flash(t("password.mismatch"), "error")
        else:
            db.update("users", user["id"], {"password_hash": generate_password_hash(p1), "last_login": now_utc()})
            db.commit()
            session.clear()
            session["uid"] = user["id"]
            session.permanent = True
            flash(t("password.set"), "success")
            return redirect(url_for("main.home"))
    return render_template("first_time.html", person=user)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.route("/setup", methods=["GET", "POST"])
def setup():
    """Only while there is no admin tutor yet. Online it needs SETUP_CODE (a Vercel setting the owner types),
    so nobody else can claim the new app first. On this PC (127.0.0.1 only) no code is needed."""
    db = get_db()
    if db.value("SELECT id FROM users WHERE role = 'admin'"):
        return redirect(url_for("auth.login"))
    online = bool(os.environ.get("VERCEL"))
    needed = os.environ.get("SETUP_CODE", "")
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        p1, p2 = request.form.get("password", ""), request.form.get("password2", "")
        if online and (not needed or not secrets.compare_digest(request.form.get("setup_code", ""), needed)):
            flash(t("setup.wrong_code"), "error")
        elif not name or "@" not in email:
            flash(t("setup.need_name_email"), "error")
        elif len(p1) < MIN_PASSWORD:
            flash(t("password.too_short", n=MIN_PASSWORD), "error")
        elif p1 != p2:
            flash(t("password.mismatch"), "error")
        else:
            uid = db.insert("users", {"role": "admin", "name": name, "email": email, "code": new_code(db),
                                      "password_hash": generate_password_hash(p1), "lang": g.lang,
                                      "created_at": now_utc(), "last_login": now_utc()})
            db.commit()
            session.clear()
            session["uid"] = uid
            session.permanent = True
            flash(t("setup.done"), "success")
            return redirect(url_for("main.home"))
    return render_template("setup.html", online=online, code_missing=online and not needed)
