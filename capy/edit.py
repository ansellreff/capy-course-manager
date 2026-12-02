"""Changing data, the guideline way (chapter 9): form -> preview (before -> after, Save / Edit / Cancel) -> save ->
read back -> undo of the last change. Every change goes into change_log (who, when, before, after).

Each kind of record ("entity") says once which fields people TYPE; everything automatic is worked out elsewhere
(money.terms, the lists), never typed - like the blue / grey columns of the CapyCourse Excel file."""
import hashlib
import json

from flask import url_for

from . import schedule
from .auth import new_code
from .db import now_utc
from .money import CURRENCIES, fmt, nice_date, parse_amount, parse_day
from .i18n import t
from .schedule import DURATIONS, parse_time

STATUSES = ("active", "break", "stopped")


class Field:
    # small fixed choices are shown as chips (tap one) instead of a dropdown: UI pattern U3 (REFERENCE_STUDY §6)
    CHIPS = {"price_currency", "currency", "status", "class_type", "minutes", "weekday", "tz", "attendance",
             "sessions", "pay_status", "brand_color", "slip_logo", "slip_logo_size", "payment_rule", "rule_days",
             "category"}

    def __init__(self, name, kind="text", required=False, options=None, currency_field=None, help=None, cast=None,
                 secret=False):
        self.name, self.kind, self.required = name, kind, required
        self.secret = secret                # private value: hidden behind dots, an eye button shows it
        self.options = options              # list of (value, label) or a function(db) -> list
        self.currency_field = currency_field
        self.help = help
        self.cast = cast                    # e.g. int: a select whose values are numbers
        self.chips = kind == "select" and name in self.CHIPS

    def choices(self, db):
        opts = self.options(db) if callable(self.options) else (self.options or [])
        return [(str(v), lbl) for v, lbl in opts]

    def parse(self, form, db) -> tuple:
        """(value, error key or None) from the submitted form. Choices are checked against their list."""
        self._db = db
        if self.kind == "check":
            return (1 if form.get(self.name) else 0), None
        if self.kind == "multi":
            allowed = dict(self.choices(db))
            return [v for v in form.getlist(self.name) if v in allowed], None
        raw = (form.get(self.name) or "").strip()
        if not raw:
            return None, ("form.required" if self.required else None)
        if len(raw) > 2000:
            return raw[:2000], "form.too_long"
        if self.kind == "money":
            try:
                return parse_amount(raw), None
            except ValueError:
                return raw, "form.not_amount"
        if self.kind == "email":
            return raw.lower(), (None if "@" in raw else "form.not_email")
        if self.kind == "date":
            try:
                return parse_day(raw), None
            except ValueError:
                return raw, "form.not_date"
        if self.kind == "time":
            try:
                return parse_time(raw), None
            except ValueError:
                return raw, "form.not_time"
        if self.kind == "order":                        # the slip's blocks, top to bottom: each block once
            from .slip_layout import parse_order
            return (raw, None) if parse_order(raw) else (raw, "form.not_a_choice")
        if self.kind == "number":                       # e.g. sessions of a correction: + or −, may be 1.5
            try:
                n = float(raw.replace(",", ".").replace("−", "-").replace("+", ""))
            except ValueError:
                return raw, "form.not_number"
            return (int(n) if n.is_integer() else n), None
        if self.kind == "select" and raw not in dict(self.choices(self._db)):
            return raw, "form.not_a_choice"
        if self.cast:
            return self.cast(raw), None
        return raw, None

    def show(self, value, values, db, lang) -> str:
        if self.kind == "check":
            return t("yes") if value else t("no")
        if value in (None, "", []):
            return "—"
        if self.kind == "money":
            return fmt(value, (values.get(self.currency_field) if self.currency_field else None) or "IDR", lang)
        if self.kind == "date":
            return nice_date(value)
        if self.kind == "order":
            return " → ".join(t(f"slip.block.{b}") for b in str(value).split(","))
        if self.kind in ("select", "multi"):
            labels = dict(self.choices(db))
            items = value if isinstance(value, list) else [value]
            return ", ".join(labels.get(str(v), str(v)) for v in items)
        return str(value)


def fingerprint(values: dict) -> str:
    return hashlib.sha256(json.dumps(values, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- the entities

def subjects(db):
    return [(s["subject"], s["subject"]) for s in db.all("SELECT DISTINCT subject FROM course_rates ORDER BY subject")]


def class_types(db):
    found = [r["class_type"] for r in db.all("SELECT DISTINCT class_type FROM course_rates ORDER BY class_type")]
    return [(c, c) for c in found]


def tutor_options(db):
    return [(r["id"], r["name"]) for r in db.all(
        "SELECT tutors.id, users.name FROM tutors JOIN users ON users.id = tutors.user_id "
        "WHERE users.active = 1 ORDER BY users.name")]


class Tutor:
    key, list_endpoint = "tutor", "main.tutors"

    def fields(self, db):
        return [Field("name", required=True), Field("slip_name"), Field("email", "email"), Field("phone"),
                Field("courses", "multi", options=subjects), Field("active", "check"),
                Field("admin_fee_free", "check", help="help.admin_fee_free"), Field("bank"),
                Field("account_number", secret=True), Field("account_holder"), Field("started_on", "date"),
                Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT users.name, users.email, users.phone, users.active, tutors.* FROM tutors "
                   "JOIN users ON users.id = tutors.user_id WHERE tutors.id = ?", row_id)
        if not r:
            return None
        r["courses"] = [c["subject"] for c in db.all(
            "SELECT subject FROM tutor_courses WHERE tutor_id = ? ORDER BY id", row_id)]
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        return {"active": 1, "admin_fee_free": 0, "courses": []}

    def save(self, db, row_id, v):
        user = {"name": v["name"], "email": (v["email"] or "").lower() or None, "phone": v["phone"],
                "active": v["active"]}
        tutor = {k: v[k] for k in ("slip_name", "admin_fee_free", "bank", "account_number", "account_holder",
                                   "started_on", "note")}
        if row_id is None:
            uid = db.insert("users", {**user, "role": "tutor", "code": new_code(db), "created_at": now_utc()})
            row_id = db.insert("tutors", {**tutor, "user_id": uid})
        else:
            uid = db.value("SELECT user_id FROM tutors WHERE id = ?", row_id)
            db.update("users", uid, user)
            db.update("tutors", row_id, tutor)
        db.run("DELETE FROM tutor_courses WHERE tutor_id = ?", row_id)
        for subject in v["courses"] or []:
            db.insert("tutor_courses", {"tutor_id": row_id, "subject": subject})
        return row_id

    def undo_new(self, db, row_id):
        uid = db.value("SELECT user_id FROM tutors WHERE id = ?", row_id)
        db.run("UPDATE students SET tutor_id = NULL WHERE tutor_id = ?", row_id)
        db.run("DELETE FROM tutor_courses WHERE tutor_id = ?", row_id)
        db.run("DELETE FROM tutors WHERE id = ?", row_id)
        db.run("DELETE FROM users WHERE id = ?", uid)

    def title(self, v):
        return v.get("name") or ""


def update_person_active(db, user_id):
    """A person may sign in while at least one of their courses is not stopped (or before their first course)."""
    statuses = [r["status"] for r in db.all("SELECT status FROM students WHERE user_id = ?", user_id)]
    db.update("users", user_id, {"active": 1 if not statuses or any(s != "stopped" for s in statuses) else 0})


class Student:
    """The person: sign-in and contact. Their courses (tutor, prices, status) are `Course` records. Student and
    parents share this one student account (owner), so there is no parent field."""
    key, list_endpoint = "student", "main.students"

    def fields(self, db):
        # 0.15 (owner, 29 Nov 2026): the full name (how lessons are recorded in the Excel), the WhatsApp number
        # (phone) and the LINE ID; Excel Setup Q:S. The name stays the short name (nickname).
        return [Field("name", required=True, help="help.student_nickname"), Field("full_name", help="help.full_name"),
                Field("level"), Field("phone", help="help.whatsapp"), Field("line_id", help="help.line_id"),
                Field("email", "email"), Field("address"), Field("birth_date", "date"), Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM users WHERE id = ? AND role = 'student'", row_id)
        return {f.name: r.get(f.name) for f in self.fields(db)} if r else None

    def blank(self, db):
        return {}

    def save(self, db, row_id, v):
        person = {**v, "email": (v["email"] or "").lower() or None}
        if row_id is None:
            return db.insert("users", {**person, "role": "student", "code": new_code(db), "created_at": now_utc()})
        db.update("users", row_id, person)
        return row_id

    def undo_new(self, db, row_id):
        for c in db.all("SELECT id FROM students WHERE user_id = ?", row_id):
            Course().undo_new(db, c["id"])
        db.run("DELETE FROM users WHERE id = ?", row_id)

    def title(self, v):
        return v.get("name") or ""


def person_options(db):
    return [(r["id"], r["name"]) for r in db.all("SELECT id, name FROM users WHERE role = 'student' ORDER BY name")]


class Course:
    """One course of a person, like one row of the Excel's Students list: tutor (the tag), subject, class type,
    price and admin fee (blank = the CapyCourse rules), status. Switching the tutor moves the coming lessons."""
    key, list_endpoint = "course", "main.students"

    def fields(self, db):
        status = [(s, t(f"status.{s}")) for s in STATUSES]
        return [Field("user_id", "select", required=True, options=person_options),
                Field("tutor_id", "select", options=tutor_options),
                Field("subject", "select", options=subjects, help="help.subject_blank"),
                Field("class_type", "select", options=class_types),
                Field("price_currency", "select", required=True, options=[(c, c) for c in CURRENCIES]),
                Field("price", "money", currency_field="price_currency", help="help.price_blank"),
                Field("admin_fee", "money", currency_field="price_currency", help="help.admin_fee_blank"),
                Field("status", "select", required=True, options=status), Field("start_date", "date"),
                Field("nickname", help="help.course_nickname"), Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM students WHERE id = ?", row_id)
        if not r:
            return None
        for k in ("user_id", "tutor_id"):
            r[k] = None if r[k] is None else str(r[k])
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        from flask import request
        return {"user_id": request.args.get("student"), "status": "active", "price_currency": "IDR"}

    def save(self, db, row_id, v):
        course = {**v, "user_id": int(v["user_id"]), "tutor_id": int(v["tutor_id"]) if v["tutor_id"] else None}
        old_user = db.value("SELECT user_id FROM students WHERE id = ?", row_id) if row_id else None
        if row_id is None:
            row_id = db.insert("students", course)
        else:
            db.update("students", row_id, course)
            schedule.refresh_student(db, row_id)       # coming lessons follow a new tutor or status
        for uid in {course["user_id"], old_user} - {None}:
            update_person_active(db, uid)
        return row_id

    def undo_new(self, db, row_id):
        uid = db.value("SELECT user_id FROM students WHERE id = ?", row_id)
        db.run("DELETE FROM lessons WHERE student_id = ?", row_id)
        db.run("DELETE FROM slots WHERE student_id = ?", row_id)
        db.run("DELETE FROM students WHERE id = ?", row_id)
        if uid:
            update_person_active(db, uid)

    def title(self, v):
        return t("entity.course")

    def back(self, db, row_id, v):
        uid = v.get("user_id") or (db.value("SELECT user_id FROM students WHERE id = ?", row_id) if row_id else None)
        return url_for("main.student", row_id=int(uid)) if uid else url_for("main.students")


class Rate:
    key, list_endpoint = "rate", "main.rates"

    def fields(self, db):
        return [Field("subject", required=True), Field("class_type", required=True),
                Field("price", "money"), Field("admin_fee", "money", help="help.rate_admin_blank")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM course_rates WHERE id = ?", row_id)
        return {f.name: r.get(f.name) for f in self.fields(db)} if r else None

    def blank(self, db):
        return {}

    def save(self, db, row_id, v):
        if row_id is None:
            return db.insert("course_rates", dict(v))
        db.update("course_rates", row_id, dict(v))
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM course_rates WHERE id = ?", row_id)

    def title(self, v):
        return f"{v.get('subject') or ''} · {v.get('class_type') or ''}"


class Settings:
    """School details (Excel Setup AC6-AC10, AC18): one record, id 1. The school's name is part of the Brand."""
    key, list_endpoint = "settings", "main.settings"
    NAMES = ("admin_fee_default", "start_date", "slip_footer", "slip_footer_en", "signed_by", "healthy_hours")
    DEFAULTS = {"school_name": "Capy Course", "admin_fee_default": 5000,
                "slip_footer": "Terima kasih telah mengajar bersama Capy Course!",
                "slip_footer_en": "Thank you for teaching with Capy Course!", "noshow_hours": 0,
                "app_name": "Capy Course", "brand_color": "blue", "healthy_hours": 30}
    NUMBERS = ("admin_fee_default", "noshow_hours", "healthy_hours")

    def fields(self, db):
        return [Field("admin_fee_default", "money", required=True, help="help.admin_fee_default"),
                Field("start_date", "date"), Field("slip_footer", help="help.slip_footer"),
                Field("slip_footer_en", help="help.slip_footer_en"), Field("signed_by"),
                # 0.10: the weekly load's limit, one number for every tutor (Excel Setup AC26)
                Field("healthy_hours", "number", required=True, help="help.healthy_hours")]

    def check(self, db, v) -> dict:
        h = v.get("healthy_hours")
        if "healthy_hours" in v and not (isinstance(h, int) and 1 <= h <= 80):
            return {"healthy_hours": "form.hours_range"}
        return {}

    def all_values(self, db) -> dict:
        """Every school setting, also the name (Brand): what the slip and the Excel copy read."""
        return {**self.load(db), "school_name": Brand().load(db)["school_name"]}

    def load(self, db, row_id=1):
        """A setting never saved shows its starting value; one saved empty stays empty."""
        out = {}
        for name in self.NAMES:
            row = db.one("SELECT value FROM settings WHERE key = ?", name)
            v = self.DEFAULTS.get(name) if row is None else row["value"]
            out[name] = int(v) if name in self.NUMBERS and v not in (None, "") else v
        return out

    def blank(self, db):
        return self.load(db)

    def save(self, db, row_id, v):
        for name in self.NAMES:
            db.set_setting(name, v[name])
        return 1

    def undo_new(self, db, row_id):
        pass

    def title(self, v):
        return t("settings.school")


class PaySettings(Settings):
    """Payment settings: extra instructions on the Pay page, the 'no show' moment, the e-mail for proofs.
    Settings page, part 2 (the payment accounts are part 3, their own list)."""
    key = "pay_settings"
    STAGE_SWITCHES = ("remind_before", "remind_day", "remind_late3", "remind_late7", "remind_late14")
    NAMES = ("payment_info", "noshow_hours", "notify_email", "payment_rule", "rule_days") + STAGE_SWITCHES
    DEFAULTS = {**Settings.DEFAULTS, "payment_rule": "warn", "rule_days": 7, **{s: 1 for s in STAGE_SWITCHES}}
    NUMBERS = ("noshow_hours", "rule_days") + STAGE_SWITCHES

    def fields(self, db):
        from .payments import NOSHOW_CHOICES
        noshow = [(h, t("noshow.off") if h < 0 else t("noshow.at_start") if h == 0 else t("noshow.hours", n=h))
                  for h in NOSHOW_CHOICES]
        rules = [(r, t(f"rule.{r}")) for r in ("keep", "warn", "pause")]
        days = [(d, t("rule.days_n", n=d)) for d in (3, 7, 14, 30)]
        return [Field("payment_info", "textarea", help="help.payment_info"),
                Field("noshow_hours", "select", required=True, options=noshow, cast=int, help="help.noshow"),
                Field("notify_email", "email", required=True, help="help.notify_email", secret=True),
                Field("payment_rule", "select", required=True, options=rules, help="help.payment_rule"),
                Field("rule_days", "select", required=True, options=days, cast=int, help="help.rule_days")] + \
            [Field(s, "check", help=f"help.{s}") for s in self.STAGE_SWITCHES]

    def load(self, db, row_id=1):
        """No hidden 'empty = default': an e-mail never set starts as the admin tutor's own, written in the box."""
        out = super().load(db, row_id)
        if not out.get("notify_email"):
            out["notify_email"] = admin_email(db)
        return out

    def title(self, v):
        return t("settings.payments")


def color_options(db):
    from .brand import COLORS
    return [(c, t(f"color.{c}")) for c in COLORS]


class Brand(Settings):
    """The brand (Settings → Brand): school name (on the slip; Excel Setup AC8), the app's name (top of every page),
    a tagline and a contact line (both may go on the slip; Excel Setup AC21, AC22), the main colour. The logo is
    its own step (upload, Settings → Brand)."""
    key = "brand"
    NAMES = ("school_name", "app_name", "tagline", "contact_line", "brand_color", "app_url")

    def fields(self, db):
        return [Field("school_name", required=True, help="help.school_name"),
                Field("app_name", required=True, help="help.app_name"), Field("tagline", help="help.tagline"),
                Field("contact_line", help="help.contact_line"),
                Field("brand_color", "select", required=True, options=color_options, help="help.brand_color"),
                Field("app_url", help="help.app_url")]

    def check(self, db, v) -> dict:
        url = (v.get("app_url") or "").strip()
        if url and not (url.startswith("https://") or url.startswith("http://")) or " " in url:
            return {"app_url": "form.not_address"}
        if url:
            v["app_url"] = url.rstrip("/")
        return {}

    def title(self, v):
        return t("brand.title")

    def back(self, db, row_id, v):
        return url_for("main.settings", _anchor="brand")


class SlipLayout(Settings):
    """The salary slip's layout (slip designer): the blocks in order, shown or hidden, the parts of the top, the logo
    (place, size), the brand colour, the title in both languages (Excel Setup AC19, AC20)."""
    key = "slip_layout"
    form_template = "slip_designer.html"
    from .slip_layout import DEFAULTS as _D, NAMES, SWITCHES as NUMBERS
    DEFAULTS = {**Settings.DEFAULTS, **_D}

    def fields(self, db):
        from .slip_layout import HEADER_PARTS, HIDEABLE, LOGO_PLACES, LOGO_SIZES
        return ([Field("slip_order", "order", required=True)]
                + [Field(f"slip_show_{p}", "check") for p in HEADER_PARTS]
                + [Field("slip_logo", "select", required=True, options=[(x, t(f"slip.logo_{x}")) for x in LOGO_PLACES]),
                   Field("slip_logo_size", "select", required=True,
                         options=[(x, t(f"slip.size_{x}")) for x in LOGO_SIZES]),
                   Field("slip_color", "check", help="help.slip_color")]
                + [Field(f"slip_show_{b}", "check") for b in HIDEABLE]
                + [Field("slip_title_id", required=True), Field("slip_title_en", required=True)])

    def on_post(self, values, form):
        """Without JavaScript: the ↑ / ↓ buttons send 'block:up' / 'block:down' and the form comes back."""
        from .slip_layout import parse_order
        move = form.get("move", "")
        order = parse_order(values.get("slip_order"))
        if order and ":" in move:
            block, way = move.split(":", 1)
            if block in order:
                i = order.index(block)
                j = i - 1 if way == "up" else i + 1
                if 0 <= j < len(order):
                    order[i], order[j] = order[j], order[i]
                    values["slip_order"] = ",".join(order)
        return values

    def designer(self, db, values) -> dict:
        """The made-up sample slip in both languages, drawn with `values` (the designer's live preview and the
        preview before saving)."""
        from flask import g, render_template
        from markupsafe import Markup
        from .tutor_pay import sample_slip
        from .tutor_pay_pages import slip_view, this_month
        month = this_month()
        out = {}
        for lang in ("id", "en"):
            tutor, sl = sample_slip(month, g.rate["idr_per_ntd"], lang)
            out[lang] = Markup(render_template("_slip.html", designer=True,
                                               **slip_view(db, lang, tutor, sl, values)))
        return {"samples": out}

    def title(self, v):
        return t("slip.layout_title")

    def back(self, db, row_id, v):
        return url_for("main.settings", _anchor="slip")


def admin_email(db) -> str | None:
    row = db.one("SELECT email FROM users WHERE role = 'admin' AND active = 1 AND email IS NOT NULL AND email != '' "
                 "ORDER BY id LIMIT 1")
    return row["email"] if row else None


# ---------------------------------------------------------------- schedule: weekly times, lessons, reports

def weekday_options(db):
    return [(i, t(f"day.{i}")) for i in range(7)]


def tz_options(db):
    return [("+7", t("tz.+7")), ("+8", t("tz.+8"))]


def minute_options(db):
    return [(m, t("minutes", n=m)) for m in DURATIONS]


def student_options(db):
    """Courses to choose for a weekly time or a lesson: 'Person · Subject Class type (Tutor)'."""
    out = []
    for r in db.all("SELECT s.id, s.subject, s.class_type, u.name, tu.name AS tutor FROM students s "
                    "JOIN users u ON u.id = s.user_id LEFT JOIN tutors t ON t.id = s.tutor_id "
                    "LEFT JOIN users tu ON tu.id = t.user_id WHERE s.status != 'stopped' ORDER BY u.name, tu.name"):
        what = " ".join(x for x in (r["subject"], r["class_type"]) if x)
        out.append((r["id"], f"{r['name']} · {what}" + (f" ({r['tutor']})" if r["tutor"] else "")))
    return out


def my_tutor_id(db, user) -> int | None:
    return db.value("SELECT id FROM tutors WHERE user_id = ?", user["id"])


class Slot:
    """A weekly time of a student (e.g. every Monday 16:00, 60 minutes, Indonesia time)."""
    key, list_endpoint = "slot", "main.students"

    def fields(self, db):
        return [Field("student_id", "select", required=True, options=student_options),
                Field("weekday", "select", required=True, options=weekday_options, cast=int),
                Field("start_time", "time", required=True, help="help.time"),
                Field("minutes", "select", required=True, options=minute_options, cast=int),
                Field("tz", "select", required=True, options=tz_options),
                Field("valid_from", "date", help="help.valid_from"), Field("valid_until", "date"),
                Field("active", "check")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM slots WHERE id = ?", row_id)
        if not r:
            return None
        r["student_id"] = str(r["student_id"])
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        from flask import g, request
        return {"student_id": request.args.get("student"), "minutes": 60, "tz": g.tz, "active": 1,
                "valid_from": schedule.today_in(g.tz).isoformat()}      # written in the box, not "empty = today"

    def save(self, db, row_id, v):
        values = {**v, "student_id": int(v["student_id"])}
        if row_id is None:
            row_id = db.insert("slots", {**values, "created_on": schedule.today_in(v["tz"]).isoformat()})
        else:
            db.update("slots", row_id, values)
        schedule.refresh_slot(db, row_id)
        return row_id

    def undo_new(self, db, row_id):
        db.run(f"DELETE FROM lessons WHERE slot_id = ? AND {schedule.UNTOUCHED}", row_id)
        db.run("UPDATE lessons SET slot_id = NULL WHERE slot_id = ?", row_id)
        db.run("DELETE FROM slots WHERE id = ?", row_id)

    review_template = "_slot_review.html"

    def review(self, db, values, row_id=None) -> dict | None:
        """0.10: a note (never a stop) when the time is outside the tutor's teaching hours or over the healthy
        hours per week."""
        from .free_slots import slot_notes
        sid, day, start = values.get("student_id"), values.get("weekday"), values.get("start_time")
        if not (sid and str(sid).isdigit() and day is not None and start and values.get("minutes")):
            return None
        tid = db.value("SELECT tutor_id FROM students WHERE id = ?", int(sid))
        notes = slot_notes(db, tid, int(day), start, int(values["minutes"]), values.get("tz") or "+7", row_id)
        return {"notes": notes} if notes else None

    def title(self, v):
        return f"{t('day.' + str(v.get('weekday')))} {v.get('start_time') or ''}"

    def back(self, db, row_id, v):
        """Back to the person's page (the weekly time belongs to one of their courses)."""
        sid = v.get("student_id") or (db.value("SELECT student_id FROM slots WHERE id = ?", row_id) if row_id else None)
        uid = db.value("SELECT user_id FROM students WHERE id = ?", int(sid)) if sid else None
        return url_for("main.student", row_id=uid) if uid else url_for("main.students")


class Lesson:
    """One lesson: move it, cancel it, or add an extra one (admin tutor)."""
    key, list_endpoint = "lesson", "main.schedule"
    STATUSES = ("scheduled", "cancelled")

    def fields(self, db):
        return [Field("student_id", "select", required=True, options=student_options),
                Field("tutor_id", "select", options=tutor_options, help="help.lesson_tutor"),
                Field("day", "date", required=True), Field("start_time", "time", required=True, help="help.time"),
                Field("minutes", "select", required=True, options=minute_options, cast=int),
                Field("tz", "select", required=True, options=tz_options),
                Field("status", "select", required=True, options=[(s, t(f"lesson.{s}")) for s in self.STATUSES]),
                Field("price", "money", help="help.lesson_price"), Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM lessons WHERE id = ?", row_id)
        if not r:
            return None
        for k in ("student_id", "tutor_id"):
            r[k] = None if r[k] is None else str(r[k])
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        from flask import g, request
        return {"student_id": request.args.get("student"), "day": request.args.get("day"), "minutes": 60,
                "tz": g.tz, "status": "scheduled"}

    def save(self, db, row_id, v):
        """The tutor field: empty = the course's own tutor; another tutor = a substitute for this lesson only."""
        sid = int(v["student_id"])
        tutor = int(v["tutor_id"]) if v["tutor_id"] else db.value("SELECT tutor_id FROM students WHERE id = ?", sid)
        values = {**v, "student_id": sid, "tutor_id": tutor, "edited": 1,       # edited by hand: never remade
                  "start_utc": schedule.to_utc(v["day"], v["start_time"], v["tz"])}
        if row_id is None:
            return db.insert("lessons", values)
        db.update("lessons", row_id, values)
        return row_id

    def normalize(self, db, v):
        """Before the preview: an empty tutor becomes the course's own tutor (so the preview shows who teaches)."""
        if not v.get("tutor_id") and v.get("student_id"):
            tid = db.value("SELECT tutor_id FROM students WHERE id = ?", int(v["student_id"]))
            v["tutor_id"] = str(tid) if tid else None

    def undo_new(self, db, row_id):
        db.run("DELETE FROM lessons WHERE id = ?", row_id)

    def title(self, v):
        return f"{nice_date(v.get('day'))} {v.get('start_time') or ''}"

    def back(self, db, row_id, v):
        return url_for("main.lesson", row_id=row_id) if row_id else url_for("main.schedule")


class Report:
    """The tutor's report of a lesson: attendance, sessions (1, or 2 for a 2-hour lesson, like Excel), topic,
    notes, homework. The admin tutor and the lesson's own tutor may write it."""
    key, list_endpoint = "report", "main.schedule"
    ATTENDANCE = ("present", "absent", "excused")

    def fields(self, db):
        return [Field("attendance", "select", required=True,
                      options=[(a, t(f"attendance.{a}")) for a in self.ATTENDANCE], help="help.attendance"),
                Field("sessions", "select", required=True, options=[(n, str(n)) for n in (1, 2, 3)], cast=int,
                      help="help.sessions"),
                Field("topic"),
                # 0.12: the syllabus unit taught (the only way a unit becomes done)
                Field("unit_id", "select", options=unit_options, help="help.unit_taught"),
                Field("notes", "textarea"), Field("homework", "textarea")]

    def load(self, db, row_id):
        from flask import g
        r = db.one("SELECT * FROM lessons WHERE id = ?", row_id)
        if not r:
            return None
        g.learning_course = r["student_id"]                 # the course whose units can be chosen
        r = _as_text_ids(r, "unit_id")
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        return {"sessions": 1}

    def save(self, db, row_id, v):
        from flask import g
        db.update("lessons", row_id, {**v, "unit_id": int(v["unit_id"]) if v.get("unit_id") else None,
                                      "reported_at": now_utc(), "reported_by": g.user["name"]})
        return row_id

    def undo_new(self, db, row_id):
        pass

    def title(self, v):
        return t("report.title")

    def back(self, db, row_id, v):
        return url_for("main.lesson", row_id=row_id)

    def allowed(self, db, user, row_id) -> bool:
        if user["role"] == "admin":
            return True
        lesson = db.one("SELECT tutor_id, status FROM lessons WHERE id = ?", row_id) if row_id else None
        return bool(user["role"] == "tutor" and lesson and lesson["status"] != "cancelled"
                    and lesson["tutor_id"] == my_tutor_id(db, user))


class Account:
    """One payment account (Settings → Payment accounts). Removing it archives it (active = 0): it stays in the
    records of past payments and can be restored."""
    key, list_endpoint = "account", "main.accounts"

    def fields(self, db):
        return [Field("name", required=True, help="help.account_name"), Field("bank", required=True),
                Field("account_number", required=True, help="help.account_number", secret=True),
                Field("holder", required=True),
                Field("currency", "select", required=True, options=[(c, t(f"currency.{c}")) for c in CURRENCIES]),
                Field("show_students", "check", help="help.show_students"),
                # 0.10: the balance on the bank's statement on a date (owner: "my real ACTUAL balance")
                Field("opening_balance", "money", currency_field="currency", help="help.opening_balance"),
                Field("opening_date", "date", help="help.opening_date"), Field("note", "textarea")]

    def check(self, db, v) -> dict:
        if v.get("opening_balance") is not None and not v.get("opening_date"):
            return {"opening_date": "form.opening_needs_date"}
        return {}

    def load(self, db, row_id):
        r = db.one("SELECT * FROM payment_accounts WHERE id = ?", row_id)
        return {f.name: r.get(f.name) for f in self.fields(db)} if r else None

    def blank(self, db):
        return {"currency": "IDR", "show_students": 1}

    def save(self, db, row_id, v):
        if row_id is None:
            return db.insert("payment_accounts", {**v, "active": 1})
        db.update("payment_accounts", row_id, v)
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM payment_accounts WHERE id = ?", row_id)

    def title(self, v):
        return v.get("name") or ""

    def back(self, db, row_id, v):
        return url_for("main.settings", _anchor="accounts")


def account_names(db):
    from .accounts import names
    return [(n, n) for n in names(db)]


# ---------------------------------------------------------------- tutors' pay: bonus, correction, salary payment

def all_tutor_options(db):
    """Every tutor (also inactive ones: their past months can still be paid or corrected)."""
    return [(r["id"], r["name"] + ("" if r["active"] else f" ({t('status.inactive')})")) for r in db.all(
        "SELECT tutors.id, users.name, users.active FROM tutors JOIN users ON users.id = tutors.user_id "
        "ORDER BY users.active DESC, users.name")]


def all_course_options(db):
    out = []
    for r in db.all("SELECT s.id, s.subject, s.class_type, u.name, tu.name AS tutor FROM students s "
                    "JOIN users u ON u.id = s.user_id LEFT JOIN tutors t ON t.id = s.tutor_id "
                    "LEFT JOIN users tu ON tu.id = t.user_id ORDER BY u.name, tu.name"):
        what = " ".join(x for x in (r["subject"], r["class_type"]) if x)
        out.append((r["id"], f"{r['name']} · {what}" + (f" ({r['tutor']})" if r["tutor"] else "")))
    return out


def month_options(db):
    from flask import g
    from .tutor_pay import month_name, months_choice
    found = set(months_choice(schedule.today_in(getattr(g, "tz", "+7")), 13))
    found |= {r["month"] for r in db.all("SELECT DISTINCT month FROM salary_payments")}
    found |= {r["m"] for r in db.all("SELECT DISTINCT substr(day, 1, 7) AS m FROM pay_records WHERE day IS NOT NULL")}
    return [(m, f"{month_name(m, getattr(g, 'lang', 'en'))} {m[:4]}") for m in sorted(found, reverse=True)]


def day_in_month(month: str | None) -> str:
    """The starting day of a new bonus / correction, written in the box: today in this month, else that month's
    last day."""
    from flask import g
    from .tutor_pay import shift
    today = schedule.today_in(getattr(g, "tz", "+7")).isoformat()
    if not month or len(month) != 7 or month == today[:7]:
        return today
    from datetime import date, timedelta
    return (date.fromisoformat(shift(month, 1) + "-01") - timedelta(days=1)).isoformat()


def _as_text_ids(r: dict, *names):
    for k in names:
        r[k] = None if r.get(k) is None else str(r[k])
    if isinstance(r.get("sessions"), float) and r["sessions"].is_integer():
        r["sessions"] = int(r["sessions"])
    return r


class PayRecord:
    """A row of a tutor's pay typed in the app (a Bonus or a Correction), like a row of the Excel's tutor area. Rows
    read from the Excel are shown but never changed here: a mistake there is fixed with a Correction."""
    KIND = ""
    list_endpoint = "tutorpay.month"

    def load(self, db, row_id):
        r = db.one("SELECT * FROM pay_records WHERE id = ? AND source = 'app' AND kind = ?", row_id, self.KIND)
        if not r:
            return None
        return {f.name: _as_text_ids(r, "tutor_id", "student_id").get(f.name) for f in self.fields(db)}

    def blank(self, db):
        from flask import request
        return {"tutor_id": request.args.get("tutor"), "day": day_in_month(request.args.get("month"))}

    def save(self, db, row_id, v):
        from flask import g
        sid = int(v["student_id"]) if v.get("student_id") else None
        values = {"tutor_id": int(v["tutor_id"]), "day": v["day"], "kind": self.KIND, "student_id": sid,
                  "student_name": db.value("SELECT u.name FROM students s JOIN users u ON u.id = s.user_id "
                                           "WHERE s.id = ?", sid) if sid else None,
                  "sessions": v.get("sessions"), "pay": v.get("pay"), "note": v.get("note")}
        if row_id is None:
            return db.insert("pay_records", {**values, "source": "app", "created_at": now_utc(),
                                             "created_by": g.user["name"]})
        db.update("pay_records", row_id, values)
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM pay_records WHERE id = ? AND source = 'app'", row_id)

    def title(self, v):
        return f"{t('kind.' + self.KIND)} · {_tutor_name(v['tutor_id']) if v.get('tutor_id') else ''}"

    def back(self, db, row_id, v):
        tid = v.get("tutor_id")
        if not tid and row_id:
            tid = db.value("SELECT tutor_id FROM pay_records WHERE id = ?", row_id)
        month = (v.get("day") or "")[:7]
        return url_for("tutorpay.tutor_month", tutor_id=int(tid), month=month) if tid and month else \
            url_for("tutorpay.month")


def _tutor_name(tutor_id) -> str:
    from .db import get_db
    return get_db().value("SELECT u.name FROM tutors t JOIN users u ON u.id = t.user_id WHERE t.id = ?",
                          int(tutor_id)) or ""


class Bonus(PayRecord):
    """Bonus: no student, the amount is the teacher's pay (Excel: kind Bonus, amount in G)."""
    key, KIND = "bonus", "Bonus"

    def fields(self, db):
        return [Field("tutor_id", "select", required=True, options=all_tutor_options),
                Field("day", "date", required=True), Field("pay", "money", required=True, help="help.bonus_pay"),
                Field("note", help="help.bonus_note")]


class Correction(PayRecord):
    """Correction: fixes a mistake with + / − sessions (of a student) or an amount; the reason is required."""
    key, KIND = "correction", "Correction"

    def fields(self, db):
        return [Field("tutor_id", "select", required=True, options=all_tutor_options),
                Field("day", "date", required=True, help="help.correction_day"),
                Field("student_id", "select", options=all_course_options, help="help.correction_student"),
                Field("sessions", "number", help="help.correction_sessions"),
                Field("pay", "money", help="help.correction_pay"),
                Field("note", "textarea", required=True, help="help.correction_note")]

    def check(self, db, v) -> dict:
        if v.get("sessions") is None and v.get("pay") is None:
            return {"sessions": "form.correction_needs"}
        if v.get("sessions") is not None and v.get("pay") is None and not v.get("student_id"):
            return {"student_id": "form.correction_needs_student"}
        return {}


class SalaryPayment:
    """A salary payment to a tutor (Excel RECORDS U:Z): tutor, month, paid on, amount, paid from, note. A new one
    starts with the still-to-pay amount of that month written in the box."""
    key, list_endpoint = "salary", "tutorpay.month"

    def fields(self, db):
        return [Field("tutor_id", "select", required=True, options=all_tutor_options),
                Field("month", "select", required=True, options=month_options, help="help.salary_month"),
                Field("paid_on", "date", required=True), Field("amount", "money", required=True,
                                                               help="help.salary_amount"),
                Field("paid_from", "select", options=account_names, help="help.salary_paid_from"),
                Field("note", "textarea")]

    review_template = "_salary_review.html"

    def load(self, db, row_id):
        r = db.one("SELECT * FROM salary_payments WHERE id = ? AND source = 'app'", row_id)
        return {f.name: _as_text_ids(r, "tutor_id").get(f.name) for f in self.fields(db)} if r else None

    def guard(self, db, row_id, args):
        """A new salary payment only from a tutor's month, after its review (owner, 27 Nov 2026: paying without
        seeing the lessons and the students' payments is unsafe). Returns where to go instead, or None."""
        from .tutor_pay_pages import MONTH
        tid, month = args.get("tutor", ""), args.get("month", "")
        if row_id is None and not (tid.isdigit() and MONTH.match(month)
                                   and db.value("SELECT id FROM tutors WHERE id = ?", int(tid))):
            return url_for("tutorpay.month"), "salary.choose_first"
        return None

    def fixed(self, is_new) -> set:
        """Fields shown but not changed here: a new payment belongs to the tutor and month just reviewed."""
        return {"tutor_id", "month"} if is_new else set()

    def review(self, db, values, row_id=None) -> dict | None:
        """The tutor's month next to the form: salary, already paid, still to pay, students' payments."""
        from flask import g
        from .tutor_pay import Rules, items, salary_payments, slip, start_month, student_payments, summary
        tid, month = values.get("tutor_id"), values.get("month")
        if not (tid and str(tid).isdigit() and month and len(str(month)) == 7):
            return None
        tid = int(tid)
        rules = Rules.from_db(db, g.rate["idr_per_ntd"])
        rows = items(db, rules, month, tid).get(tid, [])
        pays = [p for p in salary_payments(db, month, tid).get(tid, []) if p["id"] != row_id]   # not this one
        s = summary(rows, pays, month >= start_month(db))
        tutor = {"name": _tutor_name(tid)}
        lines = slip(tutor, rows, pays, month, rules.rate, g.lang)["lines"]
        amount = values.get("amount") or 0
        from .tutor_pay import month_name
        return {"tutor_id": tid, "month": month, "label": f"{month_name(month, g.lang)} {month[:4]}",
                "name": tutor["name"], "s": s, "students": student_payments(lines),
                "too_much": max(0, amount - max(s["left"], 0)) if amount else 0,
                "before_start": month < start_month(db)}

    def blank(self, db):
        from flask import g, request
        tid, month = request.args.get("tutor"), request.args.get("month")
        values = {"tutor_id": tid, "month": month, "paid_on": schedule.today_in(g.tz).isoformat()}
        r = self.review(db, values)
        if r:
            values["amount"] = r["s"]["left"] if r["s"]["left"] > 0 else None
        return values

    def save(self, db, row_id, v):
        from flask import g
        values = {**v, "tutor_id": int(v["tutor_id"])}
        if row_id is None:
            return db.insert("salary_payments", {**values, "source": "app", "created_at": now_utc(),
                                                 "created_by": g.user["name"]})
        db.update("salary_payments", row_id, values)
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM salary_payments WHERE id = ? AND source = 'app'", row_id)

    def title(self, v):
        return f"{t('salary.title_one')} · {_tutor_name(v['tutor_id']) if v.get('tutor_id') else ''}"

    def back(self, db, row_id, v):
        tid = v.get("tutor_id") or (db.value("SELECT tutor_id FROM salary_payments WHERE id = ?", row_id)
                                    if row_id else None)
        month = v.get("month")
        return url_for("tutorpay.tutor_month", tutor_id=int(tid), month=month) if tid and month else \
            url_for("tutorpay.month")


class LessonPay:
    """Mark a lesson paid or not paid by hand (e.g. the proof came by WhatsApp), with the account and a note."""
    key, list_endpoint = "lesson_pay", "main.schedule"

    def fields(self, db):
        return [Field("pay_status", "select", options=[("paid", t("pay_state.paid"))]),
                Field("paid_into", "select", options=account_names), Field("pay_note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT pay_status, paid_into, pay_note FROM lessons WHERE id = ?", row_id)
        if not r:
            return None
        r["pay_status"] = "paid" if r["pay_status"] == "paid" else None
        return r

    def blank(self, db):
        return {}

    def save(self, db, row_id, v):
        if v["pay_status"] == "paid":
            current = db.one("SELECT paid_how, paid_at FROM lessons WHERE id = ?", row_id)
            day = current["paid_at"] or schedule.today_in("+7").isoformat()
            db.update("lessons", row_id, {"pay_status": "paid", "paid_how": current["paid_how"] or "hand",
                                          "paid_at": day, "paid_into": v["paid_into"], "pay_note": v["pay_note"]})
        else:
            db.update("lessons", row_id, {"pay_status": None, "paid_how": None, "paid_at": None, "payment_id": None,
                                          "paid_into": v["paid_into"], "pay_note": v["pay_note"]})
        return row_id

    def undo_new(self, db, row_id):
        pass

    def title(self, v):
        return t("pay.title_lesson")

    def back(self, db, row_id, v):
        return url_for("main.lesson", row_id=row_id)


# ---------------------------------------------------------------- running the school (milestone 8, version 0.10)

def category_options(db):
    from .expenses import categories
    return [(c["name"], c["name"]) for c in categories(db)]


class Expense:
    """An operating expense (Money → Expenses; Excel sheet CAPY EXPENSES): day, category, what for, amount, paid
    from (an NTD account: the amount is in NTD), note. Removing one hides it (Undo brings it back)."""
    key, list_endpoint = "expense", "money.expenses"
    REMOVE_TABLE = "expenses"
    review_template = "_expense_review.html"

    def fields(self, db):
        return [Field("day", "date", required=True), Field("category", "select", required=True,
                                                            options=category_options),
                Field("what", required=True, help="help.expense_what"),
                Field("amount", "money", required=True, help="help.expense_amount"),
                Field("paid_from", "select", options=account_names, help="help.expense_paid_from"),
                Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM expenses WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        return {f.name: r.get(f.name) for f in self.fields(db)} if r else None

    def blank(self, db):
        from flask import g, request
        return {"day": day_in_month(request.args.get("month")) if request.args.get("month")
                else schedule.today_in(getattr(g, "tz", "+7")).isoformat()}

    def check(self, db, v) -> dict:
        return {"amount": "form.amount_positive"} if (v.get("amount") or 0) <= 0 else {}

    def review(self, db, values, row_id=None) -> dict | None:
        """An NTD account: the amount is in NTD, shown with its rupiah."""
        from flask import g
        from .expenses import account_currency, currency_of, idr
        if not values.get("amount"):
            return None
        cur = account_currency(db)
        if currency_of(values, cur) != "NTD":
            return None
        return {"ntd": values["amount"], "idr": idr(values, cur, g.rate["idr_per_ntd"])}

    def save(self, db, row_id, v):
        from flask import g
        if row_id is None:
            return db.insert("expenses", {**v, "removed": 0, "source": "app", "created_at": now_utc(),
                                          "created_by": g.user["name"]})
        db.update("expenses", row_id, dict(v))
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM expenses WHERE id = ? AND source = 'app'", row_id)
        db.run("UPDATE expenses SET removed = 1 WHERE id = ?", row_id)      # one that came from the Excel

    def title(self, v):
        return f"{t('entity.expense').capitalize()} · {v.get('what') or ''}"

    def back(self, db, row_id, v):
        return url_for("money.expenses", period=(v.get("day") or "")[:7] or None)


class ExpenseCategory:
    """One expense category (Settings → Expense categories). Renaming it renames it on its expenses too."""
    key, list_endpoint = "expense_category", "main.settings"
    REMOVE_TABLE = "expense_categories"

    def fields(self, db):
        return [Field("name", required=True, help="help.category_name")]

    def load(self, db, row_id):
        r = db.one("SELECT name FROM expense_categories WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        return dict(r) if r else None

    def blank(self, db):
        return {}

    def check(self, db, v) -> dict:
        from flask import request
        same = db.value("SELECT id FROM expense_categories WHERE lower(name) = ? AND COALESCE(removed, 0) = 0",
                        (v.get("name") or "").lower())
        return {"name": "form.category_exists"} if same and str(same) != request.form.get("row_id", "") else {}

    def save(self, db, row_id, v):
        if row_id is None:
            return db.insert("expense_categories", {"name": v["name"], "removed": 0})
        old = db.value("SELECT name FROM expense_categories WHERE id = ?", row_id)
        db.update("expense_categories", row_id, {"name": v["name"]})
        if old and old != v["name"]:
            db.run("UPDATE expenses SET category = ? WHERE category = ?", v["name"], old)
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM expense_categories WHERE id = ?", row_id)

    def title(self, v):
        return v.get("name") or ""

    def back(self, db, row_id, v):
        return url_for("main.settings", _anchor="categories")


def end_time_check(v) -> dict:
    return {"end_time": "form.same_times"} if v.get("start_time") and v.get("start_time") == v.get("end_time") \
        else {}


class TeachingHours:
    """The times a tutor can teach (day, from, to, time zone); 'to' at or before 'from' = past midnight. The admin
    tutor sets them for everyone, a tutor their own (tutor page / Profile). Free slots and the weekly load come from
    them (free_slots)."""
    key, list_endpoint = "teaching_hours", "main.free_slots"
    REMOVE_TABLE = "teaching_hours"

    def fields(self, db):
        return [Field("tutor_id", "select", required=True, options=tutor_options),
                Field("weekday", "select", required=True, options=weekday_options, cast=int),
                Field("start_time", "time", required=True, help="help.hours_from"),
                Field("end_time", "time", required=True, help="help.hours_to"),
                Field("tz", "select", required=True, options=tz_options)]

    def load(self, db, row_id):
        r = db.one("SELECT * FROM teaching_hours WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        return {f.name: _as_text_ids(r, "tutor_id").get(f.name) for f in self.fields(db)} if r else None

    def blank(self, db):
        from flask import g, request
        tid = str(my_tutor_id(db, g.user)) if g.user["role"] == "tutor" else request.args.get("tutor")
        tz = db.value("SELECT u.tz FROM tutors t JOIN users u ON u.id = t.user_id WHERE t.id = ?",
                      int(tid)) if tid and tid.isdigit() else None
        return {"tutor_id": tid, "tz": tz or g.tz}

    def fixed(self, is_new) -> set:
        from flask import g
        return {"tutor_id"} if g.user["role"] == "tutor" else set()

    def allowed(self, db, user, row_id) -> bool:
        if user["role"] == "admin":
            return True
        if user["role"] != "tutor":
            return False
        if row_id is None:
            return True
        return db.value("SELECT tutor_id FROM teaching_hours WHERE id = ?", row_id) == my_tutor_id(db, user)

    def check(self, db, v) -> dict:
        from flask import g
        if g.user["role"] == "tutor" and str(v.get("tutor_id")) != str(my_tutor_id(db, g.user)):
            return {"tutor_id": "form.not_a_choice"}             # a tutor sets only their own hours
        return end_time_check(v)

    def save(self, db, row_id, v):
        values = {**v, "tutor_id": int(v["tutor_id"])}
        if row_id is None:
            return db.insert("teaching_hours", {**values, "removed": 0})
        db.update("teaching_hours", row_id, values)
        return row_id

    def undo_new(self, db, row_id):
        db.run("DELETE FROM teaching_hours WHERE id = ?", row_id)

    def title(self, v):
        return f"{t('day.' + str(v.get('weekday')))} {v.get('start_time') or ''}–{v.get('end_time') or ''}"

    def back(self, db, row_id, v):
        from flask import g
        if g.user["role"] == "tutor":
            return url_for("main.profile", _anchor="hours")
        tid = v.get("tutor_id") or (db.value("SELECT tutor_id FROM teaching_hours WHERE id = ?", row_id)
                                    if row_id else None)
        return url_for("main.tutor", row_id=int(tid), _anchor="hours") if tid else url_for("main.free_slots")


# ---------------------------------------------------------------- learning (milestone 10, version 0.12)

def learning_course(db) -> int | None:
    """The student course a unit / material / task belongs to: the posted form, the record being edited, or ?course=."""
    from flask import g, request
    raw = request.form.get("course_id") or getattr(g, "learning_course", None) or request.args.get("course")
    try:
        return int(raw) if raw not in (None, "") else None
    except ValueError:
        return None


def unit_options(db):
    cid = learning_course(db)
    if not cid:
        return []
    from .learning import units
    return [(u["id"], f"{u['number']}. {u['title']}") for u in units(db, cid)]


def course_label_options(db):
    """Every course, to show which course a record belongs to (it is fixed in the form)."""
    return all_course_options(db)


def check_link(v: dict, name: str) -> dict:
    url = (v.get(name) or "").strip()
    if url and (not url.startswith(("https://", "http://")) or " " in url or len(url) > 500):
        return {name: "form.not_link"}
    if url:
        v[name] = url
    return {}


class LearningRecord:
    """Shared by units, materials and tasks: they belong to one student course (fixed in the form); the admin tutor and
    the course's tutor change them; removing hides them (Undo); back to the course's Learning page."""
    TABLE = ""
    TAB = "syllabus"
    list_endpoint = "main.students"

    def load(self, db, row_id):
        from flask import g
        r = db.one(f"SELECT * FROM {self.TABLE} WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        if not r:
            return None
        g.learning_course = r["course_id"]
        return {f.name: _as_text_ids(r, "course_id", "unit_id").get(f.name) for f in self.fields(db)}

    def fixed(self, is_new) -> set:
        return {"course_id"}

    def allowed(self, db, user, row_id) -> bool:
        from .learning import access
        cid = (db.value(f"SELECT course_id FROM {self.TABLE} WHERE id = ?", row_id) if row_id
               else learning_course(db))
        return bool(cid) and access(db, user, cid) == "edit"

    def guard(self, db, row_id, args):
        if row_id is None and not learning_course(db):
            return url_for("main.students"), "learning.choose_course"
        return None

    def blank(self, db):
        cid = learning_course(db)
        return {"course_id": str(cid) if cid else None}

    def undo_new(self, db, row_id):
        db.run(f"DELETE FROM {self.TABLE} WHERE id = ?", row_id)

    def back(self, db, row_id, v):
        cid = v.get("course_id") or (db.value(f"SELECT course_id FROM {self.TABLE} WHERE id = ?", row_id)
                                     if row_id else None)
        return url_for("main.learning", course_id=int(cid), tab=self.TAB) if cid else url_for("main.students")


class Unit(LearningRecord):
    """One unit of a student course's syllabus (e.g. "3. Numbers 1-20"), added at the end of the list."""
    key, TABLE, REMOVE_TABLE, TAB = "unit", "syllabus_units", "syllabus_units", "syllabus"

    def fields(self, db):
        return [Field("course_id", "select", required=True, options=course_label_options),
                Field("title", required=True, help="help.unit_title"), Field("note", "textarea")]

    def save(self, db, row_id, v):
        values = {"course_id": int(v["course_id"]), "title": v["title"], "note": v["note"]}
        if row_id is None:
            pos = (db.value("SELECT MAX(position) FROM syllabus_units WHERE course_id = ?", values["course_id"]) or 0)
            return db.insert("syllabus_units", {**values, "position": pos + 1, "removed": 0})
        db.update("syllabus_units", row_id, values)
        return row_id

    def title(self, v):
        return v.get("title") or ""


class Material(LearningRecord):
    """A learning material: a LINK only (owner, 28 Nov 2026: nothing stored in the app), with a title, optionally
    the unit it belongs to, and a note."""
    key, TABLE, REMOVE_TABLE, TAB = "material", "materials", "materials", "materials"

    def fields(self, db):
        return [Field("course_id", "select", required=True, options=course_label_options),
                Field("title", required=True, help="help.material_title"),
                Field("url", required=True, help="help.material_url"),
                Field("unit_id", "select", options=unit_options), Field("note", "textarea")]

    def check(self, db, v) -> dict:
        return check_link(v, "url")

    def save(self, db, row_id, v):
        from flask import g
        values = {"course_id": int(v["course_id"]), "title": v["title"], "url": v["url"],
                  "unit_id": int(v["unit_id"]) if v.get("unit_id") else None, "note": v["note"]}
        if row_id is None:
            return db.insert("materials", {**values, "removed": 0, "created_at": now_utc(),
                                           "created_by": g.user["name"]})
        db.update("materials", row_id, values)
        return row_id

    def title(self, v):
        return v.get("title") or ""


class Task(LearningRecord):
    """A task the tutor gives: title, what to do, due date, optionally the unit and a link (e.g. the worksheet)."""
    key, TABLE, REMOVE_TABLE, TAB = "task", "tasks", "tasks", "tasks"

    def fields(self, db):
        return [Field("course_id", "select", required=True, options=course_label_options),
                Field("title", required=True, help="help.task_title"),
                Field("details", "textarea", help="help.task_details"),
                Field("due_date", "date", help="help.task_due"), Field("unit_id", "select", options=unit_options),
                Field("url", help="help.task_url")]

    def check(self, db, v) -> dict:
        return check_link(v, "url")

    def save(self, db, row_id, v):
        from flask import g
        values = {"course_id": int(v["course_id"]), "title": v["title"], "details": v["details"],
                  "due_date": v["due_date"], "unit_id": int(v["unit_id"]) if v.get("unit_id") else None,
                  "url": v["url"]}
        if row_id is None:
            return db.insert("tasks", {**values, "removed": 0, "given_on": schedule.today_in(g.tz).isoformat(),
                                       "given_by": g.user["name"]})
        db.update("tasks", row_id, values)
        return row_id

    def title(self, v):
        return v.get("title") or ""


class TaskHandIn:
    """The student hands a task in: done, a note, a link to their work (links only). Only their own task, and not
    after it was scored."""
    key, list_endpoint = "task_handin", "main.my_learning"

    def fields(self, db):
        return [Field("title"), Field("handed_in", "check", help="help.handed_in"), Field("student_note", "textarea"),
                Field("work_url", help="help.work_url")]

    def fixed(self, is_new) -> set:
        return {"title"}                                  # which task: shown, never changed here

    def load(self, db, row_id):
        r = db.one("SELECT * FROM tasks WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        if not r:
            return None
        return {"title": r["title"], "handed_in": 1 if r["done_at"] else 0, "student_note": r["student_note"],
                "work_url": r["work_url"]}

    def blank(self, db):
        return {}

    def allowed(self, db, user, row_id) -> bool:
        r = db.one("SELECT k.score, s.user_id FROM tasks k JOIN students s ON s.id = k.course_id WHERE k.id = ?",
                   row_id) if row_id else None
        return bool(r) and user["role"] == "student" and r["user_id"] == user["id"] and r["score"] is None

    def check(self, db, v) -> dict:
        return check_link(v, "work_url")

    def save(self, db, row_id, v):
        db.update("tasks", row_id, {"done_at": now_utc() if v["handed_in"] else None,
                                    "student_note": v["student_note"], "work_url": v["work_url"]})
        return row_id

    def undo_new(self, db, row_id):
        pass

    def title(self, v):
        return t("entity.task_handin").capitalize()

    def back(self, db, row_id, v):
        cid = db.value("SELECT course_id FROM tasks WHERE id = ?", row_id)
        return url_for("main.learning", course_id=cid, tab="tasks") if cid else url_for("main.my_learning")


class TaskScore:
    """The tutor scores a task 0-100 with a short comment (owner, 28 Nov 2026)."""
    key, list_endpoint = "task_score", "main.students"

    def fields(self, db):
        return [Field("title"), Field("score", "number", required=True, help="help.score"),
                Field("feedback", "textarea")]

    def fixed(self, is_new) -> set:
        return {"title"}                                  # which task: shown, never changed here

    def load(self, db, row_id):
        r = db.one("SELECT title, score, feedback FROM tasks WHERE id = ? AND COALESCE(removed, 0) = 0", row_id)
        return dict(r) if r else None

    def blank(self, db):
        return {}

    def allowed(self, db, user, row_id) -> bool:
        from .learning import access
        cid = db.value("SELECT course_id FROM tasks WHERE id = ?", row_id) if row_id else None
        return bool(cid) and access(db, user, cid) == "edit"

    def check(self, db, v) -> dict:
        s = v.get("score")
        return {} if isinstance(s, int) and 0 <= s <= 100 else {"score": "form.score_range"}

    def save(self, db, row_id, v):
        from flask import g
        db.update("tasks", row_id, {"score": v["score"], "feedback": v["feedback"],
                                    "scored_at": now_utc() if v["score"] is not None else None,
                                    "scored_by": g.user["name"] if v["score"] is not None else None})
        return row_id

    def undo_new(self, db, row_id):
        pass

    def title(self, v):
        return t("entity.task_score").capitalize()

    def back(self, db, row_id, v):
        cid = db.value("SELECT course_id FROM tasks WHERE id = ?", row_id)
        return url_for("main.learning", course_id=cid, tab="tasks") if cid else url_for("main.students")


def remove(db, user, entity, row_id) -> int:
    """Remove one record of a kind that hides instead of deleting (expense, category, teaching hours): logged, so
    the message offers Undo. Returns the change_log id."""
    db.run(f"UPDATE {entity.REMOVE_TABLE} SET removed = 1 WHERE id = ?", row_id)
    log_id = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"],
                                      "entity": entity.key, "row_id": row_id, "action": "remove",
                                      "before": json.dumps({"removed": 0}), "after": json.dumps({"removed": 1})})
    db.commit()
    return log_id


# where to go after saving / cancelling, for the first four kinds
Tutor.back = lambda self, db, row_id, v: url_for("main.tutor", row_id=row_id) if row_id else url_for("main.tutors")
Student.back = lambda self, db, row_id, v: (url_for("main.student", row_id=row_id) if row_id
                                            else url_for("main.students"))
Rate.back = lambda self, db, row_id, v: url_for("main.rates")
Settings.back = lambda self, db, row_id, v: url_for("main.settings")

ENTITIES = {e.key: e for e in (Tutor(), Student(), Course(), Rate(), Settings(), PaySettings(), Brand(), SlipLayout(),
                               Slot(), Lesson(), Report(), LessonPay(), Account(), Bonus(), Correction(),
                               SalaryPayment(), Expense(), ExpenseCategory(), TeachingHours(), Unit(), Material(),
                               Task(), TaskHandIn(), TaskScore())}
ONE_RECORD = ("settings", "pay_settings", "brand", "slip_layout")      # always id 1: "change", never "new"


def allowed(entity, db, user, row_id) -> bool:
    """Who may change a record: the admin tutor everything; others only where the kind of record says so."""
    check = getattr(entity, "allowed", None)
    return check(db, user, row_id) if check else user["role"] == "admin"


def read_form(entity, db, form) -> tuple[dict, dict]:
    values, errors = {}, {}
    for f in entity.fields(db):
        values[f.name], err = f.parse(form, db)
        if err:
            errors[f.name] = err
    if not errors and hasattr(entity, "normalize"):
        entity.normalize(db, values)
    if not errors and hasattr(entity, "check"):         # rules between fields (e.g. a correction needs something)
        errors.update(entity.check(db, values))
    if entity.key == "account" and not errors:
        same = db.value("SELECT id FROM payment_accounts WHERE lower(name) = ?", values["name"].lower())
        if same and str(same) != form.get("row_id", ""):
            errors["name"] = "form.account_exists"
    if entity.key == "rate" and not errors:
        same = db.value("SELECT id FROM course_rates WHERE subject = ? AND class_type = ?",
                        values["subject"], values["class_type"])
        if same and str(same) != form.get("row_id", ""):
            errors["class_type"] = "form.rate_exists"
    return values, errors


def preview_rows(entity, db, before: dict | None, after: dict, lang: str) -> list[dict]:
    rows = []
    for f in entity.fields(db):
        b = f.show(before.get(f.name), before, db, lang) if before else "—"
        a = f.show(after.get(f.name), after, db, lang)
        rows.append({"label": t(f"field.{f.name}"), "before": b, "after": a, "changed": b != a, "secret": f.secret})
    return rows


def save_change(entity, db, user, row_id, before, after) -> tuple[int, int]:
    """Write, log, commit, read back. Returns (row id, change_log id)."""
    new_id = entity.save(db, row_id, after)
    log_id = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"],
                                      "entity": entity.key, "row_id": new_id,
                                      "action": "create" if row_id is None else "update",
                                      "before": json.dumps(before) if before else None,
                                      "after": json.dumps(after)})
    db.commit()
    if fingerprint(entity.load(db, new_id)) != fingerprint(after):     # read back: it must be what was previewed
        raise RuntimeError("read-back mismatch")
    return new_id, log_id


def undo(db, user, log_id) -> str | None:
    """Undo the user's own LAST change (only that one). Returns an error key, or None when done."""
    last = db.one("SELECT * FROM change_log WHERE user_id = ? AND undone = 0 AND action != 'undo' "
                  "ORDER BY id DESC LIMIT 1", user["id"])
    if not last or last["id"] != log_id:
        return "undo.only_last"
    if last["entity"] == "payment" and last["action"] in ("proof_confirmed", "proof_rejected"):
        from .payments import reopen                # an accepted / rejected proof goes back to "to check"
        try:
            reopen(db, user, last["row_id"])
        except ValueError:
            return "undo.changed_since"
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "learning_copy":           # a copied syllabus: exactly the copied units and materials go
        from .learning import undo_copy
        undo_copy(db, last["after"])
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "monthly_report":          # a monthly report marked as shared: not shared again
        db.run("DELETE FROM monthly_reports_shared WHERE id = ?", last["row_id"])
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "reminder":                # a reminder marked as sent: back on today's list
        db.run("DELETE FROM reminders_sent WHERE id = ?", last["row_id"])
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "onedrive_excel" and last["action"] == "updated":   # 0.17: the OneDrive file as it was
        from flask import current_app
        import os
        from .onedrive_sync import undo as undo_onedrive
        base = current_app.config.get("EXCEL_DIR") or os.path.join(os.path.dirname(current_app.root_path), "excel")
        error = undo_onedrive(db, last, base)
        if error:
            return error
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "logo":                    # a new / removed logo: the one before comes back
        if (db.setting("logo_id") or "") != (last["after"] or ""):
            return "undo.changed_since"
        db.set_setting("logo_id", last["before"] or "")
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] == "account_state":           # an account removed / restored: put its state back
        db.update("payment_accounts", last["row_id"], json.loads(last["before"]))
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["action"] == "remove" and hasattr(ENTITIES.get(last["entity"]), "REMOVE_TABLE"):    # back again
        db.run(f"UPDATE {ENTITIES[last['entity']].REMOVE_TABLE} SET removed = 0 WHERE id = ?", last["row_id"])
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
        db.commit()
        return None
    if last["entity"] not in ENTITIES:              # an import: undone by restoring the checkpoint made before it
        return "undo.use_checkpoint"
    entity = ENTITIES[last["entity"]]
    current = entity.load(db, last["row_id"])
    if current is None or fingerprint(current) != fingerprint(json.loads(last["after"])):
        return "undo.changed_since"
    if last["action"] == "create":
        entity.undo_new(db, last["row_id"])
    else:
        entity.save(db, last["row_id"], json.loads(last["before"]))
    db.run("UPDATE change_log SET undone = 1 WHERE id = ?", log_id)
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": entity.key,
                             "row_id": last["row_id"], "action": "undo", "before": last["after"],
                             "after": last["before"]})
    db.commit()
    return None
