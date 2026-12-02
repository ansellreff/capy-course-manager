"""Change notes (owner, 28 Nov 2026: "I can know what's the change / update"):
- the **import note**: what an import would change in the app (the app's data now vs the Excel's), item by item;
- the **export note**: what changed in the updated Excel copy since the previous export (the snapshot logged with each
  export vs the data now), written into the copy's WORKFLOW_CHANGE NOTE sheet and kept in the export log.
Both logs (import_log, export_log) keep every version until the owner deletes one (Data page)."""
import json
import os

from .db import now_utc

# the words for each field, as in the Setup headers / the app
F = {"slip_name": "Name on the slip", "active": "Active", "admin_fee_free": "Admin fee free", "bank": "Bank",
     "account_number": "Account number", "account_holder": "Account holder", "holder": "Account holder",
     "started_on": "Started on", "note": "Note", "class_type": "Class type", "price": "Price per session",
     "admin_fee": "Admin fee", "status": "Status", "subject": "Subject", "price_currency": "Currency",
     "currency": "Currency", "opening_balance": "Starting balance", "opening_date": "Starting balance date",
     "day": "Date", "student": "Student", "kind": "Kind", "sessions": "Sessions", "pay": "Teacher's pay",
     "paid_into": "Paid into", "received": "Received", "received_on": "Received on", "month": "Month",
     "paid_on": "Paid on", "amount": "Amount", "paid_from": "Paid from", "category": "Category", "what": "What for",
     "hours": "Teaching hours", "tutor": "Tutor", "balance": "Current balance", "full_name": "Full name",
     "phone": "WhatsApp number", "line_id": "LINE ID", "nickname": "Nickname", "joined": "Joined",
     "split": "Split"}
SETTING_WORDS = {"admin_fee_default": "Default admin fee", "start_date": "Start date", "school_name": "School name",
                 "slip_footer": "Slip footer", "signed_by": "Signed by", "slip_footer_en": "Slip footer (English)",
                 "slip_title_id": "Slip title (Indonesian)", "slip_title_en": "Slip title (English)",
                 "tagline": "Tagline", "contact_line": "Contact line", "payment_rule": "Payment rule",
                 "payment_rule_text": "Payment rule", "rule_days": "Payment rule days",
                 "reminder_stages_text": "Payment reminders", "healthy_hours": "Healthy hours per week",
                 "remind_before": "Reminder 3 days before", "remind_day": "Reminder on the day",
                 "remind_late3": "Reminder 3 days late", "remind_late7": "Reminder 7 days late",
                 "remind_late14": "Reminder 14 days late"}
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
STATUS = {"active": "Active", "break": "On break", "stopped": "Stopped"}


def _v(x):
    """A value as it is compared and shown: whole numbers without .0, empty = None."""
    if x is None or x == "":
        return None
    if isinstance(x, bool):
        return int(x)
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def show(x) -> str:
    x = _v(x)
    if x is None:
        return "—"
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return f"{x:,.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else f"{x:,}"
    return str(x)


def diff(old: dict, new: dict, removed: set | None = None) -> list[dict]:
    """old / new: {section: {item: {field: value}}} -> entries {section, item, kind, changes: [[field, before, after]]}.
    removed: the sections where an item missing in `new` counts as removed (others: left out)."""
    out = []
    for section in list(dict.fromkeys(list(new) + list(old))):
        a, b = old.get(section, {}), new.get(section, {})
        for item in b:
            if item not in a:
                out.append({"section": section, "item": item, "kind": "added",
                            "changes": [[f, None, _v(v)] for f, v in b[item].items() if _v(v) is not None]})
            else:
                ch = [[f, _v(a[item].get(f)), _v(v)] for f, v in b[item].items() if _v(a[item].get(f)) != _v(v)]
                if ch:
                    out.append({"section": section, "item": item, "kind": "changed", "changes": ch})
        if removed is None or section in removed:
            for item in a:
                if item not in b:
                    out.append({"section": section, "item": item, "kind": "removed", "changes": []})
    return out


def line(e: dict) -> str:
    """One entry in words, e.g. 'Changed · Students and courses · Ayu (Tina): Price per session 60,000 → 65,000'."""
    what = {"added": "New", "changed": "Changed", "removed": "Removed"}[e["kind"]]
    head = f"{what} · {e['section']} · {e['item']}"
    if e["kind"] == "changed":
        return head + ": " + "; ".join(f"{F.get(f, SETTING_WORDS.get(f, f))} {show(b)} → {show(c)}"
                                       for f, b, c in e["changes"])
    if e["kind"] == "added" and e["changes"]:
        return head + ": " + "; ".join(f"{F.get(f, SETTING_WORDS.get(f, f))} {show(c)}" for f, _b, c in e["changes"])
    return head


def summary(entries: list[dict]) -> dict:
    return {k: sum(1 for e in entries if e["kind"] == k) for k in ("added", "changed", "removed")}


def grouped(entries: list[dict]) -> list[tuple[str, list[dict]]]:
    out: dict[str, list] = {}
    for e in entries:
        out.setdefault(e["section"], []).append(e)
    return list(out.items())


# ---------------------------------------------------------------- the export side: what the copy holds

def _hours_text(rows) -> str:
    return "; ".join(f"{DAYS[wd]} {a}–{b} GMT{tz}" for wd, a, b, tz in sorted(rows))


def snapshot(db, practice: bool = False) -> dict:
    """What an updated copy holds, item by item (the typed data the export writes, and a few counts and balances),
    to compare one export with the next."""
    from .excel_export import SETTING_CELLS, app_data
    app = app_data(db, practice)
    snap: dict = {}
    snap["Tutors"] = {t["name"]: {k: t.get(k) for k in ("slip_name", "active", "admin_fee_free", "bank",
                                                          "account_number", "account_holder", "started_on", "note")}
                      for t in app["tutors"]}
    snap["Students and courses"] = {
        f"{c['name']} ({c['tutor_name'] or 'no tutor'})": {
            "class_type": c["class_type"], "price": c["price"], "admin_fee": c["admin_fee"],
            "status": STATUS.get(c["status"], c["status"]), "subject": c["subject"], "note": c["note"],
            "price_currency": c.get("price_currency") or "IDR"} for c in app["courses"]}
    snap["Course rates"] = {f"{r['subject']} · {r['class_type']}": {"price": r["price"], "admin_fee": r["admin_fee"]}
                            for r in app["rates"]}
    snap["Settings"] = {"School settings": {key: app["settings"].get(key) for key in SETTING_CELLS.values()}}
    snap["Payment accounts"] = {a["name"]: {k: a.get(k) for k in ("bank", "account_number", "holder", "currency",
                                                                   "opening_balance", "opening_date")}
                                for a in app["accounts"]}
    hours: dict = {}
    for h in app["hours"]:
        hours.setdefault(h["tutor_name"], set()).add((h["weekday"], h["start_time"], h["end_time"], h["tz"]))
    snap["Teaching hours"] = {t: {"hours": _hours_text(rows)} for t, rows in hours.items()}
    snap["Lessons from the app"] = {
        f"App #{les['id']}": {"day": les["day"], "student": les["student_name"], "tutor": les["tutor_name"],
                              "sessions": les["sessions"] or 1, "paid_into": les.get("paid_into"),
                              "received": "Yes" if les.get("pay_status") == "paid" else None}
        for les in app["lessons"]}
    snap["Bonuses and corrections from the app"] = {
        f"pay #{p['id']}": {"kind": p["kind"], "tutor": p["tutor_name"], "day": p["day"], "student": p["student_name"],
                            "sessions": p["sessions"], "pay": p["pay"], "note": p["note"]} for p in app["pay_records"]}
    snap["Salary payments from the app"] = {
        f"salary #{s['id']}": {"tutor": s.get("tutor_name"), "month": s["month"], "paid_on": s["paid_on"],
                               "amount": s["amount"], "paid_from": s["paid_from"]} for s in app["salary"]}
    from .money import current_rate
    from .expenses import rows as expense_rows
    rate = current_rate(db, fetch=False)["idr_per_ntd"]
    snap["Operating expenses"] = {
        f"expense #{e['id']}": {"day": e["day"], "category": e["category"], "what": e["what"], "amount": e["amount"],
                                "paid_from": e["paid_from"]} for e in expense_rows(db, "", rate, not practice)}
    from .money_overview import per_account
    from .tutor_pay import Rules
    snap["Bank balances"] = {a["account"]: {"balance": a["balance"], "currency": a["currency"]}
                             for a in per_account(db, Rules.from_db(db, rate), not practice)}
    real = "" if practice else " AND COALESCE(u.is_practice, 0) = 0"
    count = lambda sql: db.value(sql) or 0
    snap["Counts"] = {"Totals": {
        "Lesson reports": count("SELECT COUNT(*) FROM lessons l JOIN students s ON s.id = l.student_id JOIN users u "
                                f"ON u.id = s.user_id WHERE l.attendance IS NOT NULL{real}"),
        "Syllabus units": count("SELECT COUNT(*) FROM syllabus_units su JOIN students s ON s.id = su.course_id JOIN "
                                f"users u ON u.id = s.user_id WHERE COALESCE(su.removed, 0) = 0{real}"),
        "Tasks": count("SELECT COUNT(*) FROM tasks k JOIN students s ON s.id = k.course_id JOIN users u ON "
                       f"u.id = s.user_id WHERE COALESCE(k.removed, 0) = 0{real}"),
        "Monthly reports shared": count("SELECT COUNT(*) FROM monthly_reports_shared m JOIN users u ON "
                                        f"u.id = m.person_id WHERE 1 = 1{real}")}}
    return snap


def _jsonable(snap: dict) -> dict:
    return json.loads(json.dumps(snap, default=str))


def previous_export(db, practice: bool) -> dict | None:
    return db.one("SELECT * FROM export_log WHERE practice = ? AND snapshot IS NOT NULL ORDER BY id DESC LIMIT 1",
                  1 if practice else 0)


def export_note(db, practice: bool = False) -> dict:
    """The note for the export about to be made: the snapshot now and its differences from the previous export."""
    snap = _jsonable(snapshot(db, practice))
    prev = previous_export(db, practice)
    entries = diff(json.loads(prev["snapshot"]), snap) if prev else []
    return {"snapshot": snap, "entries": entries, "previous": dict(prev) if prev else None}


def log_export(db, path: str, base_dir: str, note: dict, made_by: str, practice: bool = False) -> int:
    """After the copy passed its check: one entry in the export log (kept until the owner deletes it)."""
    eid = db.insert("export_log", {
        "made_at": now_utc(), "made_by": made_by, "file": os.path.relpath(path, base_dir).replace("\\", "/"),
        "practice": 1 if practice else 0, "size": os.path.getsize(path), "previous_id": (note["previous"] or {}).get("id"),
        "note": json.dumps(note["entries"]), "snapshot": json.dumps(note["snapshot"])})
    db.commit()
    return eid


def log_import(db, user: dict, file: str | None, entries: list[dict], counts: dict) -> int:
    iid = db.insert("import_log", {"at": now_utc(), "who": user["name"], "file": file, "note": json.dumps(entries),
                                   "counts": json.dumps(counts)})
    db.commit()
    return iid


def adopt_files(db, base_dir: str):
    """Copies made before the logs existed (or by hand) are listed too, so each can be deleted from the Data page."""
    import glob
    known = {r["file"] for r in db.all("SELECT file FROM export_log")} | \
            {r["file"] for r in db.all("SELECT file FROM import_log WHERE file IS NOT NULL")}
    for path in sorted(glob.glob(os.path.join(base_dir, "exports", "**", "capycourse_export_*.xlsx"), recursive=True)):
        rel = os.path.relpath(path, base_dir).replace("\\", "/")
        if rel not in known:
            db.insert("export_log", {"made_at": None, "made_by": "before the log", "file": rel,
                                     "practice": 1 if "practice" in os.path.basename(path) else 0,
                                     "size": os.path.getsize(path), "note": None, "snapshot": None})
    for path in sorted(glob.glob(os.path.join(base_dir, "source", "*.xlsx"))):
        rel = os.path.relpath(path, base_dir).replace("\\", "/")
        if rel not in known:
            db.insert("import_log", {"at": None, "who": "before the log", "file": rel, "note": None, "counts": None})
    db.commit()


# ---------------------------------------------------------------- the import side: the app now vs the Excel

def import_note(db, data: dict) -> list[dict]:
    """What importing this workbook would change in the app, item by item. New and changed items for every part;
    removed only where the import really removes (the Excel's own pay rows and salary payments of its year)."""
    from .edit import Settings
    from .importer import SALARY_FIELDS, _expense_key
    app, xl = {}, {}
    tutor_keys = ("slip_name", "active", "admin_fee_free", "bank", "account_number", "account_holder", "started_on",
                  "note")
    app["Tutors"] = {r["name"]: {k: r.get(k) for k in tutor_keys} for r in db.all(
        "SELECT t.*, u.name, u.active FROM tutors t JOIN users u ON u.id = t.user_id")}
    xl["Tutors"] = {t["name"]: {k: t.get(k) for k in tutor_keys} for t in data["tutors"]}
    course_keys = ("class_type", "price", "admin_fee", "status", "subject", "note", "price_currency")
    rows = db.all("SELECT s.*, COALESCE(NULLIF(s.nickname, ''), u.name) AS name, u.full_name, u.phone, u.line_id, "
                  "tu.name AS tutor_name FROM students s JOIN users u ON u.id = s.user_id "
                  "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id")
    label = lambda name, tutor: f"{name} ({tutor or 'no tutor'})"
    norm_status = lambda s: STATUS.get(s, s)
    # 0.17: each Setup row is compared with the course the import takes for it (importer.match_courses); where one
    # nickname has two children at one tutor, the full name is in the label too
    from .importer import match_courses, rename_plan, tutor_ids
    from .student_names import text_key
    fulls: dict[tuple, set] = {}
    for s in data["students"]:
        fulls.setdefault((text_key(s["name"]), text_key(s["tutor"])), set()).add(text_key(s.get("full_name")))
    xl_label = [label(f"{s['name']} · {s.get('full_name') or '—'}" if len(fulls[(text_key(s["name"]),
                                                                                text_key(s["tutor"]))]) > 1
                      else s["name"], s["tutor"]) for s in data["students"]]
    by_id = {r["id"]: r for r in rows}
    app_label = {}
    for i, c in enumerate(match_courses(db, data["students"], tutor_ids(db))):
        if c and c["id"] not in app_label:
            app_label[c["id"]] = xl_label[i]
    app["Students and courses"] = {app_label.get(r["id"]) or label(r["name"], r["tutor_name"]):
                                   {**{k: r.get(k) for k in course_keys}, "status": norm_status(r["status"])}
                                   for r in rows}
    xl["Students and courses"] = {xl_label[i]: {**{k: s.get(k) for k in course_keys}, "status": norm_status(s["status"])}
                                  for i, s in enumerate(data["students"])}
    # 0.15: full name, WhatsApp, LINE ID (Setup Q:S): compared where the Excel has a value (an empty cell keeps the app's)
    course_of = {lab: by_id[cid] for cid, lab in app_label.items()}
    for i, s in enumerate(data["students"]):
        item = xl_label[i]
        for k in ("full_name", "phone", "line_id"):
            if s.get(k):
                xl["Students and courses"][item][k] = s[k]
                if item in app["Students and courses"]:
                    app["Students and courses"][item][k] = (course_of.get(item) or {}).get(k)
    app["Course rates"] = {f"{r['subject']} · {r['class_type']}": {"price": r["price"], "admin_fee": r["admin_fee"]}
                           for r in db.all("SELECT * FROM course_rates")}
    xl["Course rates"] = {f"{r['subject']} · {r['class_type']}": {"price": r["price"], "admin_fee": r["admin_fee"]}
                          for r in data["rates"]}
    from .edit import Brand, PaySettings, SlipLayout
    now = {**Settings().all_values(db), **Brand().load(db), **SlipLayout().load(db), **PaySettings().load(db)}
    typed = {k: v for k, v in data.get("settings", {}).items() if v is not None}
    app["Settings"] = {"School settings": {k: now.get(k) for k in typed}}
    xl["Settings"] = {"School settings": typed}
    acc_keys = ("bank", "account_number", "holder", "currency", "opening_balance", "opening_date")
    have_acc = {a["name"].casefold(): a for a in db.all("SELECT * FROM payment_accounts")}
    app["Payment accounts"] = {a["name"]: {k: a.get(k) for k in acc_keys} for a in have_acc.values()}
    xl["Payment accounts"] = {}
    for a in data.get("accounts", []):
        old = have_acc.get(a["name"].casefold(), {})
        name = old.get("name", a["name"])
        xl["Payment accounts"][name] = {k: (a.get(k) if a.get(k) is not None else old.get(k)) for k in acc_keys}
    hours_now: dict = {}
    for h in db.all("SELECT h.*, u.name FROM teaching_hours h JOIN tutors t ON t.id = h.tutor_id JOIN users u "
                    "ON u.id = t.user_id WHERE COALESCE(h.removed, 0) = 0"):
        hours_now.setdefault(h["name"], set()).add((h["weekday"], h["start_time"], h["end_time"], h["tz"]))
    xl_hours: dict = {}
    for teacher, wd, start, end, tz in data.get("hours", []):
        xl_hours.setdefault(teacher, set()).add((wd, start, end, tz))
    app["Teaching hours"] = {t: {"hours": _hours_text(hours_now.get(t, set()))} for t in xl_hours}
    xl["Teaching hours"] = {t: {"hours": _hours_text(rows)} for t, rows in xl_hours.items()}
    year = data.get("year")
    if year:
        app["Lesson rows from the Excel"] = {
            f"{r['tutor']} · row {r['excel_row']}": {f: r[f] for f in ("day", "student_name", "kind", "sessions",
                                                                       "price", "pay", "paid_into", "note",
                                                                       "received", "received_on")}
            for r in db.all("SELECT p.*, u.name AS tutor FROM pay_records p JOIN tutors t ON t.id = p.tutor_id "
                            "JOIN users u ON u.id = t.user_id WHERE p.source = 'excel' AND p.excel_year = ?", year)}
        xl["Lesson rows from the Excel"] = {
            f"{r['tutor']} · row {r['row']}": {"day": r["day"], "student_name": r["student"], "kind": r["kind"],
                                               "sessions": r["sessions"], "price": r["price"], "pay": r["pay"],
                                               "paid_into": r["paid_into"], "note": r["note"],
                                               "received": r["received"], "received_on": r["received_on"]}
            for r in data.get("pay_rows", []) if not r["app"]}
        app["Salary payments from the Excel"] = {
            f"row {r['excel_row']}": {"tutor": r["tutor"], **{f: r[f] for f in SALARY_FIELDS}}
            for r in db.all("SELECT s.*, u.name AS tutor FROM salary_payments s JOIN tutors t ON t.id = s.tutor_id "
                            "JOIN users u ON u.id = t.user_id WHERE s.source = 'excel' AND s.excel_year = ?", year)}
        xl["Salary payments from the Excel"] = {
            f"row {r['row']}": {"tutor": r["tutor"], **{f: r[f] for f in SALARY_FIELDS}}
            for r in data.get("salary", []) if not r["app"]}
    have_exp = {_expense_key(e) for e in db.all("SELECT * FROM expenses WHERE COALESCE(removed, 0) = 0")}
    xl["Operating expenses"] = {f"row {e['row']}": {"day": e["day"], "category": e["category"], "what": e["what"],
                                                    "amount": e["amount"], "paid_from": e["paid_from"]}
                                for e in data.get("expenses", []) if _expense_key(e) not in have_exp}
    for section in ("Tutors", "Students and courses", "Course rates", "Payment accounts"):   # names match like Excel:
        spelled = {k.casefold(): k for k in xl.get(section, {})}                               # capitals do not count
        app[section] = {spelled.get(k.casefold(), k): v for k, v in app.get(section, {}).items()}
    entries = diff(app, xl, removed={"Lesson rows from the Excel", "Salary payments from the Excel"})
    from .importer import regroup_preview
    entries = regroup_preview(db, data) + entries                 # 0.15: joins and splits first
    for r in rename_plan(db, data):                               # 0.17: lessons follow a corrected full name
        entries.append({"section": "Lesson rows renamed", "item": f"{r['tutor']}", "kind": "changed",
                        "changes": [["student", r["old"], f"{r['new']} ({r['rows']} lesson rows)"]]})
    for e in entries:                                     # the words the pay rows use
        e["changes"] = [["student" if f == "student_name" else f, b, c] for f, b, c in e["changes"]]
    return entries
