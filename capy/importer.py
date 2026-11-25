"""Import from the CapyCourse Excel file (a downloaded copy of the workbook). READ ONLY: the workbook is opened
values-only (no macros, no formulas run) and never saved.

Only the TYPED columns are read (docs/capycourse-excel-study.md):
  CAPYCOURSE SETUP  Teachers A:J (C skipped: automatic) rows 6-55 · Students P:W rows 6-505 · Course rates AK:AN
                    rows 6-25 · Teacher courses AQ:AR rows 6-255 · Settings AC6-AC10, AC17
  CAPYCOURSE LESSONS  per teacher area only "student" and "paid into", to see who pays into the NTD account."""
from datetime import date, datetime

SETUP, LESSONS = "CAPYCOURSE SETUP", "CAPYCOURSE LESSONS"
AREAS, AREA_WIDTH, LESSON_FIRST, LESSON_LAST = 30, 14, 6, 1505


def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def _amount(v) -> int | None:
    if isinstance(v, bool) or v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    try:
        return int(round(float(str(v).replace(".", "").replace(",", ""))))
    except ValueError:
        return None


def _day(v) -> str | None:
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    return None


def _rows(ws, first_row, last_row, first_col, last_col):
    return ws.iter_rows(min_row=first_row, max_row=last_row, min_col=first_col, max_col=last_col, values_only=True)


def read_workbook(file) -> dict:
    """-> {"tutors", "students", "rates", "settings", "problems"} with plain values (no formulas)."""
    from openpyxl import load_workbook
    wb = load_workbook(file, read_only=True, data_only=True)
    try:
        if SETUP not in wb.sheetnames:
            return {"error": "import.no_setup_sheet"}
        ws = wb[SETUP]
        problems = []
        courses: dict[str, list] = {}
        for r in _rows(ws, 6, 255, 43, 44):                        # AQ:AR Teacher courses
            teacher, course = _text(r[0]), _text(r[1])
            if teacher and course and course not in courses.setdefault(teacher.casefold(), []):
                courses[teacher.casefold()].append(course)
        tutors = []
        for r in _rows(ws, 6, 55, 1, 10):                          # A:J (C automatic, skipped)
            name = _text(r[0])
            if not name:
                continue
            tutors.append({"name": name, "slip_name": _text(r[1]) or None, "active": 0 if _text(r[3]) == "No" else 1,
                           "admin_fee_free": 1 if _text(r[4]).lower() == "yes" else 0, "bank": _text(r[5]) or None,
                           "account_number": _text(r[6]) or None, "account_holder": _text(r[7]) or None,
                           "started_on": _day(r[8]), "note": _text(r[9]) or None,
                           "courses": courses.get(name.casefold(), [])})
        tutor_names = {t["name"].casefold() for t in tutors}
        students = []
        for r in _rows(ws, 6, 505, 16, 23):                        # P:W
            name = _text(r[0])
            if not name:
                continue
            tutor = _text(r[1])
            if tutor and tutor.casefold() not in tutor_names:
                problems.append(("import.unknown_tutor", name))
            students.append({"name": name, "tutor": tutor, "class_type": _text(r[2]) or None,
                             "price": _amount(r[3]), "admin_fee": _amount(r[4]),
                             "status": "stopped" if _text(r[5]) == "No" else "active",
                             "subject": _text(r[6]) or None, "note": _text(r[7]) or None, "price_currency": "IDR"})
        rates = []
        for r in _rows(ws, 6, 25, 37, 40):                         # AK:AN
            if _text(r[0]) and _text(r[1]):
                rates.append({"subject": _text(r[0]), "class_type": _text(r[1]), "price": _amount(r[2]),
                              "admin_fee": _amount(r[3])})
        cell = {row: r[0] for row, r in zip(range(6, 18), _rows(ws, 6, 17, 29, 29))}   # AC6:AC17
        settings = {"admin_fee_default": _amount(cell.get(6)), "start_date": _day(cell.get(7)),
                    "school_name": _text(cell.get(8)) or None, "slip_footer": _text(cell.get(9)) or None,
                    "signed_by": _text(cell.get(10)) or None}
        ntd_account = _text(cell.get(17))
        if ntd_account and LESSONS in wb.sheetnames:
            _mark_ntd_students(wb[LESSONS], students, ntd_account)
        return {"tutors": tutors, "students": students, "rates": rates, "settings": settings, "problems": problems}
    finally:
        wb.close()


def _mark_ntd_students(ws, students, ntd_account):
    """A student whose lessons are mostly paid into the NTD account has their own price / admin fee in NTD
    (bot/course.py CourseSetup.is_ntd)."""
    last_col = 1 + AREAS * AREA_WIDTH
    counts: dict[tuple, list] = {}
    teachers = []
    for i, row in enumerate(_rows(ws, 1, LESSON_LAST, 2, last_col), start=1):
        if i == 1:
            teachers = [_text(row[s * AREA_WIDTH]) for s in range(AREAS)]
            continue
        if i < LESSON_FIRST:
            continue
        for s, teacher in enumerate(teachers):
            if not teacher:
                continue
            student = _text(row[s * AREA_WIDTH + 1])
            if student:
                c = counts.setdefault((teacher.casefold(), student.casefold()), [0, 0])
                c[0] += 1
                c[1] += _text(row[s * AREA_WIDTH + 6]) == ntd_account
    for st in students:
        n, ntd = counts.get((st["tutor"].casefold(), st["name"].casefold()), (0, 0))
        if n and ntd * 2 > n:
            st["price_currency"] = "NTD"


# ---------------------------------------------------------------- compare with the app, then write

def plan(db, data: dict) -> dict:
    """What the import would do, per record: new / update / same (nothing is written)."""
    tutors = {r["name"].casefold(): r for r in db.all(
        "SELECT t.*, u.name, u.active FROM tutors t JOIN users u ON u.id = t.user_id")}
    students = {(r["name"].casefold(), (r["tutor_name"] or "").casefold()): r for r in db.all(
        "SELECT s.*, u.name, tu.name AS tutor_name FROM students s JOIN users u ON u.id = s.user_id "
        "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id")}
    rates = {(r["subject"], r["class_type"]): r for r in db.all("SELECT * FROM course_rates")}

    def action(old, new, keys):
        if old is None:
            return "new"
        return "same" if all((old.get(k) if old.get(k) != "" else None) == new.get(k) for k in keys) else "update"

    out = {"tutors": [], "students": [], "rates": []}
    for t in data["tutors"]:
        out["tutors"].append({**t, "action": action(tutors.get(t["name"].casefold()), t,
                                                    ("slip_name", "active", "admin_fee_free", "bank", "account_number",
                                                     "account_holder", "started_on", "note"))})
    for s in data["students"]:
        out["students"].append({**s, "action": action(students.get((s["name"].casefold(), s["tutor"].casefold())), s,
                                                      ("class_type", "price", "admin_fee", "status", "subject", "note",
                                                       "price_currency"))})
    for r in data["rates"]:
        out["rates"].append({**r, "action": action(rates.get((r["subject"], r["class_type"])), r,
                                                   ("price", "admin_fee"))})
    for kind in ("tutors", "students", "rates"):
        out[f"n_{kind}"] = {a: sum(x["action"] == a for x in out[kind]) for a in ("new", "update", "same")}
    return out


def apply(db, data: dict, user: dict) -> dict:
    """Write the import (after the preview). A checkpoint is made by the caller first."""
    from .auth import new_code
    from .db import now_utc
    for r in data["rates"]:
        db.run("INSERT INTO course_rates (subject, class_type, price, admin_fee) VALUES (?, ?, ?, ?) "
               "ON CONFLICT (subject, class_type) DO UPDATE SET price = excluded.price, admin_fee = excluded.admin_fee",
               r["subject"], r["class_type"], r["price"], r["admin_fee"])
    for key, value in data["settings"].items():
        if value is not None:
            db.set_setting(key, value)
    tutor_id = {}
    for t in data["tutors"]:
        row = db.one("SELECT t.id, t.user_id FROM tutors t JOIN users u ON u.id = t.user_id WHERE lower(u.name) = ?",
                     t["name"].lower())
        fields = {k: t[k] for k in ("slip_name", "admin_fee_free", "bank", "account_number", "account_holder",
                                    "started_on", "note")}
        if row:
            db.update("users", row["user_id"], {"name": t["name"], "active": t["active"]})
            db.update("tutors", row["id"], fields)
            tid = row["id"]
        else:
            uid = db.insert("users", {"role": "tutor", "name": t["name"], "active": t["active"], "code": new_code(db),
                                      "created_at": now_utc()})
            tid = db.insert("tutors", {**fields, "user_id": uid})
        if t["courses"]:
            db.run("DELETE FROM tutor_courses WHERE tutor_id = ?", tid)
            for c in t["courses"]:
                db.insert("tutor_courses", {"tutor_id": tid, "subject": c})
        tutor_id[t["name"].casefold()] = tid
    for s in data["students"]:
        tid = tutor_id.get(s["tutor"].casefold())
        row = db.one("SELECT s.id, s.user_id FROM students s JOIN users u ON u.id = s.user_id "
                     "WHERE lower(u.name) = ? AND " + ("s.tutor_id = ?" if tid else "s.tutor_id IS NULL"),
                     s["name"].lower(), *([tid] if tid else []))
        fields = {k: s[k] for k in ("class_type", "price", "admin_fee", "status", "subject", "note", "price_currency")}
        fields["tutor_id"] = tid
        if row:
            db.update("users", row["user_id"], {"name": s["name"], "active": 0 if s["status"] == "stopped" else 1})
            db.update("students", row["id"], fields)
        else:
            uid = db.insert("users", {"role": "student", "name": s["name"], "code": new_code(db),
                                      "active": 0 if s["status"] == "stopped" else 1, "created_at": now_utc()})
            db.insert("students", {**fields, "user_id": uid})
    counts = {"tutors": len(data["tutors"]), "students": len(data["students"]), "rates": len(data["rates"])}
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "import",
                             "action": "import", "after": str(counts)})
    db.commit()
    return counts
