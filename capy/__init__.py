"""Capy Course Manager: the Flask app factory."""
import os
import secrets
from datetime import timedelta

from flask import Flask, g, request, session

VERSION = "0.13"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_env_file(path: str):
    """KEY=VALUE lines from .env (this PC only; never committed) into the environment, unless already set."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    online = bool(os.environ.get("VERCEL"))
    if not online and not (config or {}).get("TESTING"):
        load_env_file(os.path.join(ROOT, ".env"))
    app.config.update(
        DATABASE_URL=os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"),
        SQLITE_PATH=os.path.join(ROOT, "data", "capy.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=online,
        # Uploads: Vercel takes at most 4.5 MB per request; on this PC the whole Excel workbook may be bigger.
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
        MAX_CONTENT_LENGTH=(4 if online else 80) * 1024 * 1024,
    )
    app.config.update(config or {})
    # Online without a database yet: run on a temporary file (wiped at every restart) and say so on every page.
    app.config["TEMPORARY_DB"] = online and not app.config["DATABASE_URL"]
    if app.config["TEMPORARY_DB"]:
        app.config["SQLITE_PATH"] = "/tmp/capy-temporary.sqlite3"

    from . import auth, data, live, money_pages, pay, tutor_pay_pages, views
    from .db import close_db, get_db
    from .i18n import LANGS, t
    from .money import RATE_SOURCE, convert, current_rate, fmt, local_time, nice_date
    from .practice import add_course_rates

    app.register_blueprint(auth.bp)
    app.register_blueprint(views.bp)
    app.register_blueprint(data.bp)
    app.register_blueprint(pay.bp)
    app.register_blueprint(tutor_pay_pages.bp)
    app.register_blueprint(live.bp)
    app.register_blueprint(money_pages.bp)
    app.teardown_appcontext(close_db)

    with app.app_context():                 # tables + starting course rates, once per start
        db = get_db()
        db.create_schema()
        if not db.value("SELECT COUNT(*) FROM course_rates"):
            add_course_rates(db)
        # The session key lives in the database (made once), so nothing secret has to be typed anywhere.
        key = os.environ.get("SECRET_KEY") or db.setting("secret_key")
        if not key:
            key = secrets.token_hex(32)
            db.set_setting("secret_key", key)
            db.commit()
        app.secret_key = key

    @app.before_request
    def load_user():
        db = get_db()
        uid = session.get("uid")
        g.user = db.one("SELECT * FROM users WHERE id = ? AND active = 1", uid) if uid else None
        if uid and not g.user:
            session.clear()
        wanted = (g.user or {}).get("lang") or session.get("lang") or \
            request.accept_languages.best_match(list(LANGS)) or "en"
        g.lang = wanted if wanted in LANGS else "en"
        g.currency = (g.user or {}).get("currency") or "IDR"
        g.tz = (g.user or {}).get("tz") or "+7"
        g.rate = current_rate(db, fetch=not app.config.get("TESTING"))
        auth.check_csrf()

    @app.after_request
    def safety_headers(resp):
        resp.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self'; "
                                                   "script-src 'self'; frame-ancestors 'none'; "
                                                   # sharing a report opens WhatsApp after the form (milestone 7)
                                                   "form-action 'self' https://wa.me https://api.whatsapp.com")
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "same-origin"
        if online:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000"
        return resp

    def money(amount_idr, currency=None):
        """An amount (in rupiah unless `currency` says NTD) in the user's currency, plus the other one small."""
        if amount_idr is None:
            return {"main": "—", "other": ""}
        cur = currency or "IDR"
        mine = g.currency
        other = "NTD" if mine == "IDR" else "IDR"
        r = g.rate["idr_per_ntd"]
        return {"main": fmt(convert(amount_idr, cur, mine, r), mine, g.lang),
                "other": fmt(convert(amount_idr, cur, other, r), other, g.lang)}

    from flask import render_template

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def error_page(err):
        code = getattr(err, "code", 500) or 500
        if code == 500:
            app.logger.error("server error on %s: %s", request.path, type(err).__name__)   # no personal data
        return render_template("error.html", code=code), code

    @app.context_processor
    def helpers():
        def tx(key):                                    # the text, or "" when there is none (examples are optional)
            text = t(key)
            return "" if text == key else text
        def num(x):                                     # sessions: 2, 1.5 (1,5 in Indonesian)
            if x is None:
                return "—"
            text = str(int(x)) if float(x).is_integer() else f"{x:g}"
            return text.replace(".", ",") if g.lang == "id" else text
        if "brand" not in g:                            # names, colour and logo of every page (Settings → Brand)
            from .brand import brand
            try:
                g.brand = brand(get_db())
            except Exception:                           # e.g. an error page while the database is away
                g.brand = {"app_name": "Capy Course", "school_name": "Capy Course", "brand_color": "blue",
                           "logo": None}
        return {"brand": g.brand, "t": t, "tx": tx, "num": num, "csrf_token": auth.csrf_token, "version": VERSION,
                "money": money,
                "fmt": fmt,
                "nice_date": nice_date, "local_time": lambda iso: local_time(iso, g.tz), "langs": LANGS,
                "rate_source": RATE_SOURCE}

    return app
