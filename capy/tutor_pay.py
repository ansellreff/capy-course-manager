"""Tutors' pay (milestone 4) with the CapyCourse Excel rules (docs/archive/TUTOR_PAY_STUDY.md):

- an app lesson counts only when reported Present: sessions x the tutor's fee (price - admin fee, money.terms);
- a row of a tutor's area (Excel rows read by the import, bonuses and corrections typed in the app), like RECORDS:
  L sessions used = the typed sessions, else 0 for a Bonus or a Correction without a student, else 1;
  P teacher's pay = the typed teacher's pay, else 0 for a Bonus, else sessions used x (price - admin fee)
  (0 without a price). A row paid into the NTD account has its prices in NTD, times the rate;
- the salary of a month = the teacher's pay of that month; still to pay = salary - its salary payments;
- the slip (CAPYCOURSE SLIP): one line per student (" (NTD)" lines in NT$), each row without a student on its own
  line (its note, else Bonus / Correction), total sessions, totals in Rp and NTD, the payment status."""
from datetime import date

from .i18n import t_in
from .money import DEFAULT_ADMIN_FEE, terms

LESSON, BONUS, CORRECTION = "Lesson", "Bonus", "Correction"
MONTHS_SHORT = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def key(name) -> str:
    return (name or "").strip().casefold()


class Rules:
    """What the pay of a row depends on: tutors (admin fee free, courses), students' courses (by tutor + name, like
    the Excel's Students list), course rates, the default admin fee, the rate and the NTD accounts."""

    def __init__(self, tutors: dict, students: dict, rates: dict, default_admin: int, idr_per_ntd: float,
                 ntd_accounts, courses_by_id: dict | None = None, names: dict | None = None):
        self.tutors, self.students, self.rates = tutors, students, rates
        self.default_admin, self.rate = default_admin, idr_per_ntd
        self.ntd_accounts = {key(a) for a in ntd_accounts if a}
        self.courses_by_id = courses_by_id or {}
        self.names = names or {}                       # tutor id -> tutor key

    @classmethod
    def from_db(cls, db, idr_per_ntd: float) -> "Rules":
        courses: dict[int, list] = {}
        for r in db.all("SELECT tutor_id, subject FROM tutor_courses ORDER BY id"):
            courses.setdefault(r["tutor_id"], []).append(r["subject"])
        tutors, names = {}, {}
        for r in db.all("SELECT t.id, t.admin_fee_free, t.slip_name, t.bank, t.account_number, t.account_holder, "
                        "u.name FROM tutors t JOIN users u ON u.id = t.user_id ORDER BY t.id"):
            names[r["id"]] = key(r["name"])
            tutors.setdefault(key(r["name"]), {**r, "courses": courses.get(r["id"], [])})
        students, by_id = {}, {}
        from .student_names import written_names
        rows = db.all("SELECT s.*, u.name, u.name AS person_name, u.full_name FROM students s "
                      "JOIN users u ON u.id = s.user_id ORDER BY s.id")
        labels = written_names(rows)
        for s in rows:
            by_id[s["id"]] = s
            if s["tutor_id"] in names:                 # an Excel row names the student by nickname or (0.15) by how
                for written in (labels.get(s["id"]), s.get("nickname"), s["name"], s.get("full_name")):   # it is written
                    if written:
                        students.setdefault((names[s["tutor_id"]], key(written)), s)
        rates = {(r["subject"], r["class_type"]): (r["price"], r["admin_fee"])
                 for r in db.all("SELECT * FROM course_rates")}
        ntd = [a["name"] for a in db.all("SELECT name FROM payment_accounts WHERE currency = 'NTD'")]
        return cls(tutors, students, rates, int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE) or DEFAULT_ADMIN_FEE),
                   idr_per_ntd, ntd, by_id, names)

    @classmethod
    def from_workbook(cls, data: dict, idr_per_ntd: float) -> "Rules":
        """The same rules on a workbook read by the import (to check the app against the Excel's own summary)."""
        tutors = {key(t["name"]): {"admin_fee_free": t["admin_fee_free"], "courses": t["courses"]}
                  for t in data["tutors"]}
        students = {}
        from .student_names import written_names
        rows = [{**s, "id": i, "tutor_id": key(s["tutor"]), "nickname": s["name"]} for i, s in enumerate(data["students"])]
        labels = written_names(rows)
        for i, s in enumerate(data["students"]):                   # 0.15: rows written with the full name too
            for written in (labels.get(i), s["name"], s.get("full_name")):
                if written:
                    students.setdefault((key(s["tutor"]), key(written)), dict(s))
        rates = {(r["subject"], r["class_type"]): (r["price"], r["admin_fee"]) for r in data["rates"]}
        admin = (data.get("settings") or {}).get("admin_fee_default") or DEFAULT_ADMIN_FEE
        return cls(tutors, students, rates, admin, idr_per_ntd, [data.get("ntd_account")])

    def is_ntd(self, paid_into) -> bool:
        return bool(paid_into) and key(paid_into) in self.ntd_accounts

    def row(self, tutor: str, kind: str | None, student: str | None, sessions, price, pay, paid_into,
            course: dict | None = None) -> dict:
        """One row of a tutor's area -> sessions used, teacher's pay (rupiah), NTD or not, subject, fee per session.
        `course`: the course itself (app rows); else it is looked up by tutor + student name (Excel rows)."""
        kind = {k.casefold(): k for k in (LESSON, BONUS, CORRECTION)}.get((kind or LESSON).casefold(), kind)
        used = sessions if sessions is not None else (0 if kind == BONUS or (kind == CORRECTION and not student)
                                                      else 1)
        ntd = self.is_ntd(paid_into)
        tk = key(tutor)
        if course is None and student:
            course = self.students.get((tk, key(student)))
        st = {k: (course or {}).get(k) for k in ("subject", "class_type", "price", "admin_fee")}
        st["price_currency"] = "NTD" if ntd else "IDR"
        subject_from = self.tutors.get(self.names.get(course["tutor_id"], tk) if course and course.get("tutor_id")
                                       else tk) or {}
        tm = terms(st, self.tutors.get(tk), subject_from.get("courses", []), self.rates, self.default_admin,
                   self.rate, price)
        if pay is not None:
            amount = pay
        elif kind == BONUS or tm["tutor_fee"] is None:
            amount = 0
        else:
            amount = used * tm["tutor_fee"]
        # RECORDS O "Student paid" = 0 for a bonus, else sessions used x price used; Q "CapyCourse keeps" = O - P
        billed = 0 if kind == BONUS or tm["price"] is None else used * tm["price"]
        return {"sessions": used, "pay": amount, "ntd": ntd, "subject": tm["subject"] or "", "fee": tm["tutor_fee"],
                "price": tm["price"], "billed": billed, "kept": billed - amount,
                "person_id": (course or {}).get("user_id")}

    def lesson(self, les: dict) -> dict:
        """An app lesson reported Present: its course's own prices (and currency), the fee of the tutor who taught
        it (a substitute's own admin-fee-free setting), the subject from the course's own tutor."""
        course = self.courses_by_id.get(les["student_id"]) or {}
        teacher = self.tutors.get(self.names.get(les["tutor_id"], ""))
        owner = self.tutors.get(self.names.get(course.get("tutor_id"), ""), {})
        tm = terms(course, teacher, owner.get("courses", []), self.rates, self.default_admin, self.rate, les["price"])
        used = les["sessions"] or 1
        pay = 0 if tm["tutor_fee"] is None else used * tm["tutor_fee"]
        billed = 0 if tm["price"] is None else used * tm["price"]
        return {"sessions": used, "pay": pay, "ntd": course.get("price_currency") == "NTD",
                "subject": tm["subject"] or "", "fee": tm["tutor_fee"], "price": tm["price"], "billed": billed,
                "kept": billed - pay}


# ---------------------------------------------------------------- the rows of a month (or a year)

def items(db, rules: Rules, prefix: str, tutor_id: int | None = None) -> dict[int, list]:
    """{tutor id: [rows]} of the days starting with `prefix` ('2026-11' or '2026'), oldest first."""
    out: dict[int, list] = {}
    from .student_names import all_written
    written = all_written(db)                          # 0.15: named like the Excel's lesson rows (full name)
    mine = " AND l.tutor_id = ?" if tutor_id else ""
    for les in db.all("SELECT l.id, l.tutor_id, l.student_id, l.day, l.sessions, l.price, l.pay_status, "
                      "l.paid_at, l.paid_into, st.user_id AS person_id, u.name AS student_name "
                      "FROM lessons l JOIN students st ON st.id = l.student_id JOIN users u ON u.id = st.user_id "
                      "WHERE l.attendance = 'present' AND l.status != 'cancelled' AND l.tutor_id IS NOT NULL "
                      f"AND l.day LIKE ?{mine} ORDER BY l.day, l.start_utc", prefix + "%",
                      *([tutor_id] if tutor_id else [])):
        out.setdefault(les["tutor_id"], []).append(
            {"source": "lesson", "id": les["id"], "day": les["day"], "kind": LESSON,
             "student": written.get(les["student_id"]) or les["student_name"],
             "note": None, "editable": False, "student_paid": les["pay_status"] == "paid", "tutor_id": les["tutor_id"],
             "person_id": les["person_id"], "paid_into": les["paid_into"],
             "received_on": les["paid_at"] if les["pay_status"] == "paid" else None, **rules.lesson(les)})
    mine = " AND tutor_id = ?" if tutor_id else ""
    for r in db.all(f"SELECT * FROM pay_records WHERE day LIKE ?{mine} ORDER BY day, id", prefix + "%",
                    *([tutor_id] if tutor_id else [])):
        tutor = rules.names.get(r["tutor_id"], "")
        course = rules.courses_by_id.get(r["student_id"]) if r["source"] == "app" and r["student_id"] else None
        lesson_row = (r["kind"] or LESSON).casefold() == LESSON.casefold() and r["source"] == "excel"
        out.setdefault(r["tutor_id"], []).append(
            {"source": r["source"], "id": r["id"], "day": r["day"], "kind": r["kind"] or LESSON,
             # a row typed in the app names its course like the lessons (0.16: the full name, as in the Excel copy)
             "student": (written.get(r["student_id"]) if r["source"] == "app" and r["student_id"] else None)
             or r["student_name"] or "", "note": r["note"], "editable": r["source"] == "app",
             # did the student pay this lesson? (Excel: Received ✓); bonuses and corrections: not a student's lesson
             "student_paid": bool(r["received"]) if lesson_row else None, "tutor_id": r["tutor_id"],
             # Received ✓ on any Excel row (also a correction of a student): what RECORDS T counts (money overview)
             "excel_received": bool(r["received"]) if r["source"] == "excel" else None,
             "paid_into": r["paid_into"],
             "received_on": (r["received_on"] or r["day"]) if r["received"] else None,
             **rules.row(tutor, r["kind"], r["student_name"], r["sessions"], r["price"], r["pay"], r["paid_into"],
                         course)})
    for rows in out.values():
        rows.sort(key=lambda i: (i["day"] or "", i["source"] != "lesson", i["id"]))
    return out


def salary_payments(db, prefix: str, tutor_id: int | None = None) -> dict[int, list]:
    out: dict[int, list] = {}
    mine = " AND tutor_id = ?" if tutor_id else ""
    for p in db.all(f"SELECT * FROM salary_payments WHERE month LIKE ?{mine} ORDER BY paid_on, id", prefix + "%",
                    *([tutor_id] if tutor_id else [])):
        out.setdefault(p["tutor_id"], []).append(p)
    return out


def start_month(db) -> str:
    """Still to pay counts from the month of the start date (Settings; Excel Setup AC7 and RECORDS "Still to pay
    (from the start month)"). Months before it show their salary, but nothing is 'still to pay' there."""
    from .edit import Settings
    return (Settings().load(db).get("start_date") or "")[:7]


def summary(rows: list, payments: list, counted: bool = True) -> dict:
    """The month of one tutor: sessions, teacher's pay of the lessons, bonuses, corrections, salary, paid, still to
    pay and a status (none / unpaid / partly / paid / before = before the start month: not counted)."""
    salary = sum(i["pay"] for i in rows)
    bonus = sum(i["pay"] for i in rows if i["kind"] == BONUS)
    correction = sum(i["pay"] for i in rows if i["kind"] == CORRECTION)
    paid = sum(p["amount"] or 0 for p in payments)
    left = round(salary - paid) if counted else 0
    if not rows and not paid:
        status = "none"
    elif not counted:                                   # before the start month: paid in full shows Paid
        status = "paid" if paid > 0 and round(salary - paid) <= 0 else "before"
    elif paid <= 0:
        status = "unpaid" if round(salary) > 0 else "none"
    else:
        status = "paid" if left <= 0 else "partly"
    return {"sessions": sum(i["sessions"] for i in rows if i["student"]), "lessons": salary - bonus - correction,
            "bonus": bonus, "correction": correction, "salary": salary, "paid": paid, "left": left,
            "status": status, "n_rows": len(rows)}


def month_overview(db, rules: Rules, month: str) -> list[dict]:
    """Every tutor with something in that month (rows or salary payments), with their summary."""
    rows, pays = items(db, rules, month), salary_payments(db, month)
    tutors = {r["id"]: r for r in db.all("SELECT t.id, u.name, u.active, u.is_practice FROM tutors t "
                                         "JOIN users u ON u.id = t.user_id")}
    counted = month >= start_month(db)
    out = []
    for tid in set(rows) | set(pays):
        if tid in tutors:
            out.append({**tutors[tid], **summary(rows.get(tid, []), pays.get(tid, []), counted)})
    return sorted(out, key=lambda r: key(r["name"]))


def year_of(db, rules: Rules, tutor_id: int, year: str) -> list[dict]:
    """The months of a year for one tutor (My pay), newest first: only months with something in them."""
    rows, pays = items(db, rules, year, tutor_id).get(tutor_id, []), salary_payments(db, year, tutor_id).get(tutor_id, [])
    months = sorted({(i["day"] or "")[:7] for i in rows if i["day"]} | {p["month"] for p in pays}, reverse=True)
    first = start_month(db)
    return [{"month": m, **summary([i for i in rows if (i["day"] or "").startswith(m)],
                                   [p for p in pays if p["month"] == m], m >= first)} for m in months]


def tutor_months(db, rules: Rules, tutor_id: int | None = None) -> list[tuple]:
    """(tutor id, month, summary) of every tutor-month with something in it: one pass over all rows."""
    rows, pays = items(db, rules, "", tutor_id), salary_payments(db, "", tutor_id)
    first = start_month(db)
    out = []
    for tid in set(rows) | set(pays):
        by_month: dict[str, tuple] = {}
        for i in rows.get(tid, []):
            if i["day"]:
                by_month.setdefault(i["day"][:7], ([], []))[0].append(i)
        for p in pays.get(tid, []):
            by_month.setdefault(p["month"], ([], []))[1].append(p)
        for m, (r, p) in by_month.items():
            out.append((tid, m, summary(r, p, m >= first)))
    return out


def still_to_pay(db, rules: Rules, before_month: str, months: list | None = None) -> dict:
    """Past months (from the start month, before `before_month`) with salary still to pay: how many tutor-months
    and how much."""
    owed = {(tid, m): s["left"] for tid, m, s in (months if months is not None else tutor_months(db, rules))
            if m < before_month and s["left"] > 0 and s["status"] != "none"}
    return {"n": len(owed), "amount": sum(owed.values()), "months": sorted({m for _, m in owed})}


def month_marks(months: list) -> dict[str, str]:
    """For the month picker: 'left' (salary still to pay), 'paid' (everything paid) or 'data' (salary, nothing to
    pay: before the start month) per month."""
    marks: dict[str, str] = {}
    for _tid, m, s in months:
        if s["status"] == "none":
            continue
        mark = "left" if s["left"] > 0 else "paid" if s["status"] == "paid" else "data"
        old = marks.get(m)
        marks[m] = "left" if "left" in (old, mark) else "data" if "data" in (old, mark) else "paid"
    return marks


def picker_years(marks: dict, *months: str) -> list[int]:
    """The years the month picker shows: from the first year with data to the latest of the given months."""
    years = [int(m[:4]) for m in list(marks) + list(months) if m]
    return list(range(min(years), max(years) + 1)) if years else []


def student_payments(lines: list) -> dict:
    """Did the students pay the lessons of this month? Lines with lessons: all paid / some not paid."""
    with_lessons = [x for x in lines if x.get("n")]
    unpaid = [x for x in with_lessons if x["paid_n"] < x["n"]]
    return {"lines": len(with_lessons), "unpaid": unpaid,
            "unpaid_lessons": sum(x["n"] - x["paid_n"] for x in unpaid)}


# ---------------------------------------------------------------- the salary slip

ID_SUBJECTS = {"English": "Inggris", "Japanese": "Jepang"}          # like the Excel slip


def subject_text(subjects: list[str], lang: str) -> str:
    text = ", ".join(subjects)
    if lang == "id":
        for en, ind in ID_SUBJECTS.items():
            text = text.replace(en, ind)
    return text


def month_name(month: str, lang: str) -> str:
    return t_in(lang, f"month.{int(month[5:7])}")


def short_date(iso_day: str | None, lang: str) -> str:
    """'2026-10-31' -> '31 Oct 2026' / '31 Okt 2026' (like the Excel slip's status)."""
    if not iso_day:
        return ""
    return f"{int(iso_day[8:10])} {t_in(lang, 'month_short.' + str(int(iso_day[5:7])))} {iso_day[:4]}"


def slip(tutor: dict, rows: list, payments: list, month: str, rate: float, lang: str) -> dict:
    """Everything the slip shows, worked out like CAPYCOURSE SLIP (B4, B5, B9, D9, B12, D12, B15:F39, F40, F41)."""
    groups: dict[str, dict] = {}
    subjects: list[str] = []
    extras = []
    for i in rows:
        if i["student"]:
            label = i["student"] + (" (NTD)" if i["ntd"] else "")
            g = groups.setdefault(label, {"label": label, "sessions": 0, "pay": 0, "ntd": i["ntd"], "n": 0,
                                          "paid_n": 0})
            g["sessions"] += i["sessions"]
            g["pay"] += i["pay"]
            if i.get("student_paid") is not None:            # a student's lesson: paid by the student or not
                g["n"] += 1
                g["paid_n"] += bool(i["student_paid"])
            if i["subject"] and i["subject"] not in subjects:
                subjects.append(i["subject"])
        else:
            extras.append({"label": i["note"] or t_in(lang, "slip.bonus" if i["kind"] == BONUS else "slip.correction"),
                           "sessions": None, "fee": None, "total": i["pay"], "currency": "IDR"})
    lines = []
    for label in sorted(groups, key=str.casefold):
        g = groups[label]
        total = round(g["pay"] / rate, 2) if g["ntd"] and rate else g["pay"]
        lines.append({"label": label, "sessions": g["sessions"], "total": total,
                      "fee": round(total / g["sessions"]) if g["sessions"] else None,
                      "currency": "NTD" if g["ntd"] else "IDR", "n": g["n"], "paid_n": g["paid_n"]})
    lines += extras
    total_idr = sum(x["total"] for x in lines if x["currency"] == "IDR")
    total_ntd = sum(x["total"] for x in lines if x["currency"] == "NTD")
    paid = sum(p["amount"] or 0 for p in payments)
    last = max((p["paid_on"] for p in payments if p["paid_on"]), default=None)
    if paid <= 0:
        status = ("unpaid", None)
    elif paid >= round(total_idr):
        status = ("paid", last)
    else:
        status = ("partly", last)
    courses = subject_text(subjects, lang)
    if not courses:                                       # nothing this month: the tutor's own course(s)
        own = tutor.get("courses") or []
        courses = t_in(lang, "slip.several_courses") if len(own) > 1 else subject_text(own, lang)
    y, m = int(month[:4]), int(month[5:7])
    last_day = (date(y + (m == 12), m % 12 + 1, 1) - date(y, m, 1)).days
    return {"lines": lines, "sessions": sum(x["sessions"] or 0 for x in lines), "total_idr": total_idr,
            "total_ntd": total_ntd, "paid": paid, "status": status, "courses": courses,
            "title_courses": subject_text(subjects, lang).upper(),
            "number": f"CC-{y}-{m:02d}-{(tutor.get('name') or '').upper()}",
            "period": f"1-{last_day} {month_name(month, lang)} {y}",
            "name": tutor.get("slip_name") or tutor.get("name") or ""}


def sample_slip(month: str, rate: float, lang: str) -> tuple[dict, dict]:
    """A made-up tutor's slip (the slip designer shows this, never a real tutor): (tutor, slip)."""
    tutor = {"name": t_in(lang, "slip.sample_tutor"), "courses": ["English"], "bank": "Bank",
             "account_holder": t_in(lang, "slip.sample_tutor"), "account_number": "1234567890"}

    def row(student, sessions, pay, kind=LESSON, ntd=False, note=None):
        return {"student": student, "sessions": sessions, "pay": pay, "kind": kind, "ntd": ntd, "note": note,
                "subject": "English" if student else "", "student_paid": True if student else None}
    rows = [row("Student A", 4, 160000), row("Student B", 3, 120000), row("Student C", 2, 190000),
            row("Student D", 2, round(2 * 450 * rate), ntd=True), row(None, 0, 50000, BONUS, note=None)]
    paid = [{"amount": 520000, "paid_on": f"{shift(month, 1)}-02"}]
    return tutor, slip(tutor, rows, paid, month, rate, lang)


def months_choice(today: date, back: int = 13) -> list[str]:
    """'2026-11', '2026-10', … (this month and the ones before), for the month pickers."""
    out, y, m = [], today.year, today.month
    for _ in range(back):
        out.append(f"{y}-{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out


def shift(month: str, n: int) -> str:
    y, m = int(month[:4]), int(month[5:7]) + n
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return f"{y}-{m:02d}"
