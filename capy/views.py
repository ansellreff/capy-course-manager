"""The pages. Who sees what: admin tutor = everything; tutor = their own students; student = their own page."""
import csv
import io
import json
import os
import re

from flask import (Blueprint, Response, abort, flash, g, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import VERSION
from .auth import MIN_PASSWORD, login_required
from .db import get_db
from .edit import ENTITIES, STATUSES, fingerprint, preview_rows, read_form, save_change, undo
from .i18n import LANGS, t
from .money import CURRENCIES, DEFAULT_ADMIN_FEE, terms

bp = Blueprint("main", __name__)
ROOT = os.path.dirname(os.path.dirname(__file__))


# ---------------------------------------------------------------- shared lookups (automatic values)

def rate_table(db) -> dict:
    return {(r["subject"], r["class_type"]): (r["price"], r["admin_fee"])
            for r in db.all("SELECT * FROM course_rates")}


def tutor_courses(db) -> dict:
    out = {}
    for r in db.all("SELECT tutor_id, subject FROM tutor_courses ORDER BY id"):
        out.setdefault(r["tutor_id"], []).append(r["subject"])
    return out


def students_query(db, where="1 = 1", *args) -> list[dict]:
    rows = db.all("SELECT s.*, u.name, u.code, u.email, u.phone, tu.name AS tutor_name, t.admin_fee_free "
                  "FROM students s JOIN users u ON u.id = s.user_id "
                  "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id "
                  f"WHERE {where} ORDER BY u.name", *args)
    rates, courses = rate_table(db), tutor_courses(db)
    default_admin = int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE))
    for r in rows:
        tutor = {"admin_fee_free": r["admin_fee_free"]} if r["tutor_id"] else None
        r["terms"] = terms(r, tutor, courses.get(r["tutor_id"], []), rates, default_admin, g.rate["idr_per_ntd"])
    return rows


def tutors_query(db, where="1 = 1", *args) -> list[dict]:
    rows = db.all("SELECT t.*, u.name, u.code, u.email, u.phone, u.active, "
                  "(SELECT COUNT(*) FROM students s WHERE s.tutor_id = t.id AND s.status != 'stopped') AS n_students "
                  f"FROM tutors t JOIN users u ON u.id = t.user_id WHERE {where} ORDER BY u.active DESC, u.name",
                  *args)
    courses = tutor_courses(db)
    for r in rows:
        r["courses"] = courses.get(r["id"], [])
    return rows


def my_tutor_id(db) -> int | None:
    return db.value("SELECT id FROM tutors WHERE user_id = ?", g.user["id"])


# ---------------------------------------------------------------- home

@bp.get("/")
@login_required()
def home():
    db = get_db()
    role = g.user["role"]
    if role == "admin":
        students = students_query(db)
        stats = {"active": sum(s["status"] == "active" for s in students),
                 "break": sum(s["status"] == "break" for s in students),
                 "no_tutor": [s for s in students if not s["tutor_id"] and s["status"] != "stopped"],
                 "tutors": tutors_query(db, "u.active = 1")}
        return render_template("home_admin.html", stats=stats)
    if role == "tutor":
        tid = my_tutor_id(db)
        return render_template("home_tutor.html",
                               students=students_query(db, "s.tutor_id = ? AND s.status != 'stopped'", tid))
    me = students_query(db, "s.user_id = ?", g.user["id"])
    return render_template("home_student.html", me=me[0] if me else None)


# ---------------------------------------------------------------- tutors

@bp.get("/tutors")
@login_required("admin")
def tutors():
    return render_template("tutors.html", tutors=tutors_query(get_db()))


@bp.get("/tutors/<int:row_id>")
@login_required("admin")
def tutor(row_id):
    db = get_db()
    found = tutors_query(db, "t.id = ?", row_id)
    if not found:
        abort(404)
    return render_template("tutor.html", tutor=found[0],
                           students=students_query(db, "s.tutor_id = ?", row_id))


# ---------------------------------------------------------------- students

@bp.get("/students")
@login_required("admin", "tutor")
def students():
    db = get_db()
    status = request.args.get("status", "all")
    q = request.args.get("q", "").strip().lower()[:60]
    where, args = ["1 = 1"], []
    if g.user["role"] == "tutor":
        where.append("s.tutor_id = ?")
        args.append(my_tutor_id(db))
    rows = students_query(db, " AND ".join(where), *args)
    counts = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    counts["all"] = len(rows)
    if status in STATUSES:
        rows = [r for r in rows if r["status"] == status]
    if q:
        rows = [r for r in rows if q in r["name"].lower() or q in (r["tutor_name"] or "").lower()]
    return render_template("students.html", students=rows, status=status, counts=counts, q=q)


@bp.get("/students/<int:row_id>")
@login_required("admin", "tutor")
def student(row_id):
    db = get_db()
    found = students_query(db, "s.id = ?", row_id)
    if not found:
        abort(404)
    s = found[0]
    if g.user["role"] == "tutor" and s["tutor_id"] != my_tutor_id(db):
        abort(403)
    return render_template("student.html", s=s)


@bp.get("/students.csv")
@login_required("admin")
def students_csv():
    db = get_db()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Student", "Tutor", "Subject", "Class type", "Price per session IDR", "Admin fee IDR",
                "Tutor's fee IDR", "Status", "Level", "Parent", "Phone", "E-mail", "Start date"])
    for s in students_query(db):
        tm = s["terms"]
        w.writerow([s["name"], s["tutor_name"] or "", tm["subject"], s["class_type"] or "", tm["price"] or "",
                    tm["admin_fee"], tm["tutor_fee"] or "", s["status"], s["level"] or "", s["parent_name"] or "",
                    s["phone"] or "", s["email"] or "", s["start_date"] or ""])
    return Response("﻿" + out.getvalue(), mimetype="text/csv",       # BOM: Excel opens it as UTF-8
                    headers={"Content-Disposition": "attachment; filename=students.csv"})


# ---------------------------------------------------------------- course rates, settings

@bp.get("/rates")
@login_required("admin")
def rates():
    db = get_db()
    rows = db.all("SELECT * FROM course_rates ORDER BY subject, class_type")
    default_admin = int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE))
    for r in rows:
        admin = r["admin_fee"] if r["admin_fee"] is not None else default_admin
        r["tutor_fee"] = None if r["price"] is None else r["price"] - admin
        r["admin_used"] = admin
    return render_template("rates.html", rates=rows)


@bp.get("/settings")
@login_required("admin")
def settings():
    db = get_db()
    return render_template("settings.html", s=ENTITIES["settings"].load(db),
                           log=db.all("SELECT * FROM change_log ORDER BY id DESC LIMIT 15"))


# ---------------------------------------------------------------- the one editing flow for every record

@bp.route("/edit/<entity>/new", methods=["GET", "POST"], defaults={"row_id": None})
@bp.route("/edit/<entity>/<int:row_id>", methods=["GET", "POST"])
@login_required("admin")
def edit(entity, row_id):
    db = get_db()
    ent = ENTITIES.get(entity) or abort(404)
    if entity == "settings":
        row_id = 1
    before = ent.load(db, row_id) if row_id is not None else None
    if row_id is not None and before is None:
        abort(404)
    is_new = before is None
    step = request.form.get("step", "form")
    values, errors = (before or ent.blank(db)), {}
    if request.method == "POST":
        values, errors = read_form(ent, db, request.form)
        if step == "cancel":
            return redirect(url_for(ent.list_endpoint))
        if step == "preview" and not errors:
            return render_template("preview.html", ent=ent, row_id=row_id, values=values, is_new=is_new, db=db,
                                   rows=preview_rows(ent, db, before, values, g.lang),
                                   values_json=json.dumps(values), before_fp=fingerprint(before or {}))
        if step == "save" and not errors:
            if fingerprint(before or {}) != request.form.get("before_fp"):
                flash(t("edit.changed_meanwhile"), "error")
            else:
                new_id, log_id = save_change(ent, db, g.user, row_id, before, values)
                flash(t("edit.saved", what=ent.title(values)), f"undo:{log_id}")
                if entity == "settings":
                    return redirect(url_for("main.settings"))
                if entity == "rate":
                    return redirect(url_for("main.rates"))
                return redirect(url_for(f"main.{entity}", row_id=new_id))
    return render_template("form.html", ent=ent, row_id=row_id, values=values, errors=errors,
                           fields=ent.fields(db), is_new=is_new, db=db)


@bp.post("/undo/<int:log_id>")
@login_required("admin")
def undo_change(log_id):
    db = get_db()
    entity = db.value("SELECT entity FROM change_log WHERE id = ?", log_id)
    error = undo(db, g.user, log_id)
    flash(t(error) if error else t("undo.done"), "error" if error else "success")
    # Back to the list: after undoing a new record, its own page no longer exists.
    return redirect(url_for(ENTITIES[entity].list_endpoint) if entity in ENTITIES else url_for("main.home"))


# ---------------------------------------------------------------- profile (own preferences and password)

@bp.route("/profile", methods=["GET", "POST"])
@login_required()
def profile():
    db = get_db()
    if request.method == "POST":
        if request.form.get("form") == "prefs":
            prefs = {"lang": request.form.get("lang"), "currency": request.form.get("currency"),
                     "tz": request.form.get("tz"), "theme": request.form.get("theme")}
            if prefs["lang"] in LANGS and prefs["currency"] in CURRENCIES and prefs["tz"] in ("+7", "+8") \
                    and prefs["theme"] in ("auto", "light", "dark"):
                db.update("users", g.user["id"], prefs)
                db.commit()
                g.lang = prefs["lang"]
                flash(t("profile.saved"), "success")
            return redirect(url_for("main.profile"))
        old, p1, p2 = (request.form.get(k, "") for k in ("old", "password", "password2"))
        if not check_password_hash(g.user["password_hash"] or "", old):
            flash(t("password.old_wrong"), "error")
        elif len(p1) < MIN_PASSWORD:
            flash(t("password.too_short", n=MIN_PASSWORD), "error")
        elif p1 != p2:
            flash(t("password.mismatch"), "error")
        else:
            db.update("users", g.user["id"], {"password_hash": generate_password_hash(p1)})
            db.commit()
            flash(t("password.changed"), "success")
        return redirect(url_for("main.profile"))
    return render_template("profile.html", langs=LANGS)


@bp.get("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
        if g.user:
            get_db().update("users", g.user["id"], {"lang": code})
            get_db().commit()
    back = request.args.get("back", "/")
    return redirect(back if back.startswith("/") and not back.startswith("//") else "/")


# ---------------------------------------------------------------- guide, what's new, version, health

def changelog_entries() -> list[dict]:
    """CHANGELOG.md -> [{version, date, title, items}], newest first (the file's own order)."""
    entries, cur = [], None
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^## (\S+) · (.+?) · (.+)$", line.strip())
            if m:
                cur = {"version": m[1], "date": m[2], "title": m[3], "items": []}
                entries.append(cur)
            elif cur and line.startswith("- "):
                cur["items"].append(line[2:].strip())
    return entries


@bp.get("/guide")
@login_required()
def guide():
    return render_template(f"guide_{g.lang}.html")


@bp.get("/whats-new")
@login_required()
def whats_new():
    return render_template("whats_new.html", entries=changelog_entries())


@bp.get("/version")
def version():
    return {"version": VERSION, "commit": (os.environ.get("VERCEL_GIT_COMMIT_SHA") or "local")[:7]}


@bp.get("/health")
def health():
    get_db().value("SELECT 1")
    return {"ok": True, "version": VERSION}
