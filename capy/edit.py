"""Changing data, the guideline way (chapter 9): form -> preview (before -> after, Save / Edit / Cancel) -> save ->
read back -> undo of the last change. Every change goes into change_log (who, when, before, after).

Each kind of record ("entity") says once which fields people TYPE; everything automatic is worked out elsewhere
(money.terms, the lists), never typed - like the blue / grey columns of the CapyCourse Excel file."""
import hashlib
import json

from .auth import new_code
from .db import now_utc
from .money import CURRENCIES, fmt, nice_date, parse_amount, parse_day
from .i18n import t

STATUSES = ("active", "break", "stopped")


class Field:
    def __init__(self, name, kind="text", required=False, options=None, currency_field=None, help=None):
        self.name, self.kind, self.required = name, kind, required
        self.options = options              # list of (value, label) or a function(db) -> list
        self.currency_field = currency_field
        self.help = help

    def choices(self, db):
        opts = self.options(db) if callable(self.options) else (self.options or [])
        return [(str(v), lbl) for v, lbl in opts]

    def parse(self, form) -> tuple:
        """(value, error key or None) from the submitted form."""
        if self.kind == "check":
            return (1 if form.get(self.name) else 0), None
        if self.kind == "multi":
            return [v for v in form.getlist(self.name) if v], None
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
                Field("account_number"), Field("account_holder"), Field("started_on", "date"),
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


class Student:
    key, list_endpoint = "student", "main.students"

    def fields(self, db):
        status = [(s, t(f"status.{s}")) for s in STATUSES]
        return [Field("name", required=True), Field("tutor_id", "select", options=tutor_options),
                Field("subject", "select", options=subjects, help="help.subject_blank"),
                Field("class_type", "select", options=class_types),
                Field("price_currency", "select", required=True, options=[(c, c) for c in CURRENCIES]),
                Field("price", "money", currency_field="price_currency", help="help.price_blank"),
                Field("admin_fee", "money", currency_field="price_currency", help="help.admin_fee_blank"),
                Field("status", "select", required=True, options=status), Field("level"),
                Field("parent_name"), Field("phone"), Field("email", "email"), Field("address"),
                Field("birth_date", "date"), Field("start_date", "date"), Field("note", "textarea")]

    def load(self, db, row_id):
        r = db.one("SELECT users.name, users.email, users.phone, students.* FROM students "
                   "JOIN users ON users.id = students.user_id WHERE students.id = ?", row_id)
        if not r:
            return None
        if r.get("tutor_id") is not None:
            r["tutor_id"] = str(r["tutor_id"])
        return {f.name: r.get(f.name) for f in self.fields(db)}

    def blank(self, db):
        return {"status": "active", "price_currency": "IDR"}

    def save(self, db, row_id, v):
        user = {"name": v["name"], "email": (v["email"] or "").lower() or None, "phone": v["phone"],
                "active": 0 if v["status"] == "stopped" else 1}
        student = {k: v[k] for k in ("subject", "class_type", "price", "admin_fee", "status", "level",
                                     "parent_name", "address", "birth_date", "start_date", "note")}
        student["price_currency"] = v["price_currency"] or "IDR"
        student["tutor_id"] = int(v["tutor_id"]) if v["tutor_id"] else None
        if row_id is None:
            uid = db.insert("users", {**user, "role": "student", "code": new_code(db), "created_at": now_utc()})
            row_id = db.insert("students", {**student, "user_id": uid})
        else:
            uid = db.value("SELECT user_id FROM students WHERE id = ?", row_id)
            db.update("users", uid, user)
            db.update("students", row_id, student)
        return row_id

    def undo_new(self, db, row_id):
        uid = db.value("SELECT user_id FROM students WHERE id = ?", row_id)
        db.run("DELETE FROM students WHERE id = ?", row_id)
        db.run("DELETE FROM users WHERE id = ?", uid)

    def title(self, v):
        return v.get("name") or ""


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
    """The school settings (Excel Setup AC6-AC10): one record, id 1."""
    key, list_endpoint = "settings", "main.settings"
    NAMES = ("school_name", "admin_fee_default", "start_date", "slip_footer", "signed_by")
    DEFAULTS = {"school_name": "Capy Course", "admin_fee_default": 5000,
                "slip_footer": "Terima kasih telah mengajar bersama Capy Course!"}

    def fields(self, db):
        return [Field("school_name", required=True),
                Field("admin_fee_default", "money", required=True, help="help.admin_fee_default"),
                Field("start_date", "date"), Field("slip_footer"), Field("signed_by")]

    def load(self, db, row_id=1):
        out = {}
        for name in self.NAMES:
            v = db.setting(name, self.DEFAULTS.get(name))
            out[name] = int(v) if name == "admin_fee_default" and v not in (None, "") else v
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
        return t("nav.settings")


ENTITIES = {e.key: e for e in (Tutor(), Student(), Rate(), Settings())}


def read_form(entity, db, form) -> tuple[dict, dict]:
    values, errors = {}, {}
    for f in entity.fields(db):
        values[f.name], err = f.parse(form)
        if err:
            errors[f.name] = err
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
        rows.append({"label": t(f"field.{f.name}"), "before": b, "after": a, "changed": b != a})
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
