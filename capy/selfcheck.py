"""The daily self-check (milestone 5; guideline chapter 10): is the app working, can it reach its data, are the free
limits far away? The result is kept in settings ("self_check"); the admin tutor's Home shows a red card when
something is wrong, and an e-mail goes to the admin tutor (Settings → E-mail for payment proofs) once per new
problem. It runs once a day: online by Vercel's daily timer (/cron/self-check), on this PC the first time the admin
tutor opens Home that day, and any time with Settings → Self-check → Check now. No personal data in it."""
import json
import os
from datetime import date, timedelta

from .db import now_utc

FREE_DB = 1024 ** 3                        # Neon free: 1 GB per project
FREE_PHOTOS = 1024 ** 3                    # Vercel Blob free: 1 GB (when photos go online)
WARN_AT = 0.8                              # warn at 80 % of a free limit
RATE_DAYS = 3                              # the exchange rate may be at most 3 days old
LESSONS_AHEAD = 7                          # lessons must be made at least a week ahead


def database_size(db) -> int | None:
    try:
        if db.pg:
            return int(db.value("SELECT pg_database_size(current_database())"))
        from flask import current_app
        return os.path.getsize(current_app.config["SQLITE_PATH"])
    except Exception:
        return None


def photos_size() -> int:
    from .storage import upload_dir
    total = 0
    if os.path.isdir(upload_dir()):
        for name in os.listdir(upload_dir()):
            total += os.path.getsize(os.path.join(upload_dir(), name))
    return total


def run(db, today: date) -> dict:
    """Check everything; returns {"at", "day", "ok", "problems": [[key, values]], "facts"}."""
    problems = []
    try:
        db.value("SELECT 1")
        reach = True
    except Exception:
        reach = False
        problems.append(["selfcheck.p_database", {}])
    facts = {"database": reach}
    if reach:
        day = db.value("SELECT MAX(day) FROM rates")
        facts["rate_day"] = day
        if not day or (today - date.fromisoformat(day)).days > RATE_DAYS:
            problems.append(["selfcheck.p_rate", {"days": RATE_DAYS}])
        until = db.setting("lessons_made_until")
        facts["lessons_until"] = until
        active = db.value("SELECT COUNT(*) FROM slots WHERE active = 1") or 0
        if active and (not until or date.fromisoformat(until) < today + timedelta(days=LESSONS_AHEAD)):
            problems.append(["selfcheck.p_lessons", {}])
        size = database_size(db)
        if size is not None:
            facts["db_percent"] = round(100 * size / FREE_DB)
            if size > WARN_AT * FREE_DB:
                problems.append(["selfcheck.p_db_full", {"percent": facts["db_percent"]}])
    photos = photos_size()
    facts["photos_percent"] = round(100 * photos / FREE_PHOTOS)
    if photos > WARN_AT * FREE_PHOTOS:
        problems.append(["selfcheck.p_photos_full", {"percent": facts["photos_percent"]}])
    from .mail import configured
    facts["mail"] = configured()
    return {"at": now_utc(), "day": today.isoformat(), "ok": not problems, "problems": problems, "facts": facts}


def last(db) -> dict | None:
    text = db.setting("self_check")
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def check_and_tell(db, today: date, force: bool = False) -> dict:
    """Run once a day (or now when forced), keep the result, e-mail the admin tutor about new problems."""
    before = last(db)
    if before and before.get("day") == today.isoformat() and not force:
        return before
    result = run(db, today)
    db.set_setting("self_check", json.dumps(result))
    # an e-mail only for a problem not told yet; one that went away and comes back is told again
    told = set(json.loads(db.setting("self_check_mailed") or "[]"))
    if any(p[0] not in told for p in result["problems"]):
        result["mailed"] = _mail(db, result)
        db.set_setting("self_check", json.dumps(result))
    db.set_setting("self_check_mailed", json.dumps(sorted(p[0] for p in result["problems"])))
    db.commit()
    return result


def _mail(db, result):
    from .edit import PaySettings
    from .i18n import t_in
    from .mail import send
    admin = db.one("SELECT lang FROM users WHERE role = 'admin' ORDER BY id LIMIT 1") or {}
    lang = admin.get("lang") or "en"
    to = PaySettings().load(db).get("notify_email")
    lines = [t_in(lang, k, **v) for k, v in result["problems"]]
    return send(to, t_in(lang, "selfcheck.mail_subject"),
         t_in(lang, "selfcheck.mail_intro") + "\n\n" + "\n".join(f"- {x}" for x in lines) + "\n\n"
         + t_in(lang, "selfcheck.mail_end"))

