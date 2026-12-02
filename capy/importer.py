"""Import from the CapyCourse Excel file (a downloaded copy of the workbook). READ ONLY: the workbook is opened
values-only (no macros, no formulas run) and never saved.

Only the TYPED columns are read (docs/studies/CAPYCOURSE_EXCEL_STUDY.md):
  CAPYCOURSE SETUP  Teachers A:J (C skipped: automatic) rows 6-55 · Students P:W rows 6-505 · Course rates AK:AN
                    rows 6-25 · Teacher courses AQ:AR rows 6-255 · Settings AC6-AC10, AC17
  CAPYCOURSE LESSONS  every row of every tutor area, typed fields only (date, student, kind, sessions, price,
                      teacher's pay, paid into, note, Received ✓, Received on) = the tutors' pay (milestone 4)
  CAPYCOURSE RECORDS  Salary payments U:Z (teacher, month, paid on, amount, paid from, note)
For the check only (never stored): Setup AC11 (year) and AC16 (rate), RECORDS AG6:AS55 (the Excel's own salary
per teacher per month), so the app's sums can be compared with the Excel's.
Rows the app itself wrote into the Excel copy ("App #…" in the note, "App · … #…" in Entered by) are not read
again: they are already in the app."""
import re
from datetime import date, datetime

SETUP, LESSONS, RECORDS = "CAPYCOURSE SETUP", "CAPYCOURSE LESSONS", "CAPYCOURSE RECORDS"
AREAS, AREA_WIDTH, LESSON_FIRST, LESSON_LAST = 30, 14, 6, 1505
PAY_FIRST, PAY_LAST = 6, 1005
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
APP_MARK = re.compile(r"App #\d+|App · .*#\d+")          # written by the app (excel_export.py): skip on import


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
    """A date cell -> ISO. A plain number is an Excel date number too (Excel's own formulas count it as a date)."""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= v < 2958466:
        from datetime import timedelta
        return (date(1899, 12, 30) + timedelta(days=int(v))).isoformat()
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
        # 0.15 (owner, 29 Nov 2026): columns inserted after P (Full name, WA Number, LINE ID) move everything right
        # of P; the layout finds them from the header row, so the original letters below still work
        from .setup_layout import from_cells
        layout = from_cells([c for c in next(_rows(ws, 5, 5, 1, 90), ())])
        S = lambda r1, r2, c1, c2: _rows(ws, r1, r2, layout.n(c1), layout.n(c2))
        problems = []
        courses: dict[str, list] = {}
        for r in S(6, 255, 43, 44):                                # AQ:AR Teacher courses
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
        width = 27 - 17 + 1
        nick = [r[0] if r else None for r in _rows(ws, 6, 505, 16, 16)]
        rest = [list(r) + [None] * (width - len(r)) for r in S(6, 505, 17, 27)]
        person = {k: [r[0] if r else None for r in _rows(ws, 6, 505, c, c)] for k, c in layout.person.items()}
        for i, (p_name, rest_row) in enumerate(zip(nick, rest)):
            r = [p_name] + rest_row                                # P, then Q:AA of the original layout
            name = _text(r[0])
            if not name:
                continue
            tutor = _text(r[1])
            if tutor and tutor.casefold() not in tutor_names:
                problems.append(("import.unknown_tutor", name))
            students.append({"name": name, "tutor": tutor, "class_type": _text(r[2]) or None,
                             "price": _amount(r[3]), "admin_fee": _amount(r[4]),
                             "status": {"no": "stopped", "break": "break"}.get(_text(r[5]).lower(), "active"),
                             "subject": _text(r[6]) or None, "note": _text(r[7]) or None, "price_currency": "IDR",
                             "currency_typed": _text(r[11]).upper() if _text(r[11]).upper() in ("IDR", "NTD") else None,
                             # 0.15: the person's full name, WhatsApp number and LINE ID (Setup Q:S when the Excel has them)
                             **{k: (_text(person[k][i]) if i < len(person[k]) else "") or None for k in person}})
        rates = []
        for r in S(6, 25, 37, 40):                                 # AK:AN
            if _text(r[0]) and _text(r[1]):
                rates.append({"subject": _text(r[0]), "class_type": _text(r[1]), "price": _amount(r[2]),
                              "admin_fee": _amount(r[3])})
        cell = {row: r[0] for row, r in zip(range(6, 27), S(6, 26, 29, 29))}           # AC6:AC26
        settings = {"admin_fee_default": _amount(cell.get(6)), "start_date": _day(cell.get(7)),
                    "school_name": _text(cell.get(8)) or None, "slip_footer": _text(cell.get(9)) or None,
                    "signed_by": _text(cell.get(10)) or None, "slip_footer_en": _text(cell.get(18)) or None,
                    # 0.6: the slip's titles, the tagline and the contact line (typed in the app or in the Excel)
                    "slip_title_id": _text(cell.get(19)) or None, "slip_title_en": _text(cell.get(20)) or None,
                    "tagline": _text(cell.get(21)) or None, "contact_line": _text(cell.get(22)) or None}
        # 0.9: the payment rule (AC23), its days (AC24) and the reminder stages (AC25), in words
        from .excel_export import rule_from_words, stages_from_words
        settings["payment_rule"] = rule_from_words(cell.get(23))
        days = _amount(cell.get(24))
        settings["rule_days"] = days if days in (3, 7, 14, 30) else None
        settings.update(stages_from_words(cell.get(25)) or {})
        # 0.10: healthy hours per week (AC26), the teaching hours (Setup BB6:BF105), the typed sheet CAPY EXPENSES
        hours_n = _amount(cell.get(26))
        settings["healthy_hours"] = hours_n if hours_n and 1 <= hours_n <= 80 else None
        from .excel_export import EXPENSES_SHEET, HOURS_FIRST, HOURS_LAST, hours_from_cells
        hours = [h for h in (hours_from_cells(list(r)) for r in S(HOURS_FIRST, HOURS_LAST, 54, 58)) if h]
        expenses = []
        if EXPENSES_SHEET in wb.sheetnames:
            from .excel_expenses import typed_rows
            expenses = [e for e in typed_rows(wb[EXPENSES_SHEET]) if not e["app_id"] and e["day"] and e["what"]
                        and e["amount"]]
        ntd_account = _text(cell.get(17))
        year = _amount(cell.get(11))
        rate = cell.get(16) if isinstance(cell.get(16), (int, float)) and not isinstance(cell.get(16), bool) else None
        month_names = [_text(r[0]) for r in S(6, 17, 34, 34)]                          # AH6:AH17
        if len([m for m in month_names if m]) != 12:
            month_names = list(MONTHS)
        # the payment accounts: names from Setup AF6:AF15 (Excel works them out from BANK ACCOUNT), details from the
        # typed block Setup AV:AZ (account, bank, account number, holder, currency) once the Excel has it
        details = {}
        for r in S(6, 25, 48, 52):
            if _text(r[0]):
                details[_text(r[0]).casefold()] = {"bank": _text(r[1]) or None, "account_number": _text(r[2]) or None,
                                                   "holder": _text(r[3]) or None,
                                                   "currency": (_text(r[4]) or "").upper() or None}
        # 0.10: the opening balances (Setup BH:BJ: account, opening balance in its currency, the balance date)
        for r in S(6, 25, 60, 62):
            if _text(r[0]) and (_amount(r[1]) is not None or _day(r[2])):
                d = details.setdefault(_text(r[0]).casefold(), {})
                d.update(opening_balance=_amount(r[1]), opening_date=_day(r[2]))
        names = list(dict.fromkeys(_text(r[0]) for r in S(6, 15, 32, 32) if _text(r[0])))
        names += [n for n in (_text(r[0]) for r in S(6, 25, 48, 48) if _text(r[0])) if n not in names]
        accounts = []
        for n in names:
            d = dict(details.get(n.casefold(), {}))
            if not d.get("currency"):
                d["currency"] = "NTD" if ntd_account and n.casefold() == ntd_account.casefold() else "IDR"
            accounts.append({"name": n, **d})
        for st in students:                              # 0.13: the currency typed in Setup AA comes first
            if st.get("currency_typed"):
                st["price_currency"] = st["currency_typed"]
        if ntd_account and LESSONS in wb.sheetnames:     # not typed: guessed from the lessons paid into NTD
            _mark_ntd_students(wb[LESSONS], students, ntd_account)
        for st in students:
            st.pop("currency_typed", None)
        pay_rows = _pay_rows(wb[LESSONS]) if LESSONS in wb.sheetnames else []
        salary, summary, money = ([], {}, {})
        if RECORDS in wb.sheetnames:
            salary, summary = _salary_rows(wb[RECORDS], month_names, year)
            money = _money_summary(wb[RECORDS])
        return {"tutors": tutors, "students": students, "rates": rates, "settings": settings, "accounts": accounts,
                "problems": problems, "pay_rows": pay_rows, "salary": salary, "year": year, "rate": rate,
                "hours": hours, "expenses": expenses,
                "ntd_account": ntd_account, "summary": summary, "money_summary": money, "logo": slip_logo(file),
                "full_name_mode": layout.full_name_mode}
    finally:
        wb.close()


def slip_logo(file) -> str | None:
    """The logo picture of the Excel's CAPYCOURSE SLIP (its drawing), checked and made smaller like an uploaded logo,
    as base64 text; None when there is none or it can't be read. The app takes it only while it has no logo."""
    import base64
    import zipfile
    from .brand import process_logo
    from .excel_export import SLIP, sheet_paths
    from .excel_slip import drawing_path, image_target, resolve
    try:
        if hasattr(file, "seek"):
            file.seek(0)
        with zipfile.ZipFile(file) as z:
            sheet = sheet_paths(z).get(SLIP)
            found = drawing_path(set(z.namelist()), z.read, sheet) if sheet else None
            if not found:
                return None
            target = image_target(z.read(found[1]).decode("utf-8"))
            if not target:
                return None
            raw = z.read(resolve(found[0], target))
        return base64.b64encode(process_logo(raw)[0]).decode("ascii")
    except Exception:                               # no logo is fine: the import goes on without it
        return None


def _number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return int(v) if float(v).is_integer() else float(v)


def _pay_rows(ws) -> list[dict]:
    """Every filled row of every tutor area (like RECORDS: date, student, kind or teacher's pay typed, and a
    teacher in row 1). `app` = written by the app itself (only counted in the check, never stored again)."""
    out, teachers = [], []
    for i, row in enumerate(_rows(ws, 1, LESSON_LAST, 2, 1 + AREAS * AREA_WIDTH), start=1):
        if i == 1:
            teachers = [_text(row[s * AREA_WIDTH]) for s in range(AREAS)]
            continue
        if i < LESSON_FIRST:
            continue
        for s, teacher in enumerate(teachers):
            if not teacher:
                continue
            b = s * AREA_WIDTH
            day, student, kind, pay = _day(row[b]), _text(row[b + 1]), _text(row[b + 2]), _number(row[b + 5])
            if not (day or student or kind or pay is not None or _text(row[b])):
                continue
            note, entered = _text(row[b + 7]), _text(row[b + 10])
            out.append({"area": s, "row": i, "tutor": teacher, "day": day, "student": student or None,
                        "kind": kind or "Lesson", "sessions": _number(row[b + 3]), "price": _number(row[b + 4]),
                        "pay": pay, "paid_into": _text(row[b + 6]) or None, "note": note or None,
                        "received": 1 if _text(row[b + 11]) else 0, "received_on": _day(row[b + 12]),
                        "app": bool(APP_MARK.search(note) or (entered.startswith("App") and APP_MARK.search(entered)))})
    return out


def _salary_rows(ws, month_names: list[str], year) -> tuple[list[dict], dict]:
    """RECORDS U:Z salary payments (+ AE Entered by), and the Excel's own salary per teacher per month (AG6:AS55).
    Note and Entered by are found by their header (0.15: a Slip number column may stand after Paid from)."""
    from .setup_layout import SALARY_FIRST, SALARY_LAST, col_number, salary_columns
    out = []
    cols = salary_columns(next(iter(_rows(ws, 5, 5, SALARY_FIRST, SALARY_LAST)), []))
    at = {k: col_number(v) - SALARY_FIRST for k, v in cols.items() if v}
    for i, r in enumerate(_rows(ws, PAY_FIRST, PAY_LAST, SALARY_FIRST, SALARY_LAST), start=PAY_FIRST):
        teacher = _text(r[0])
        if not teacher:
            continue
        month = _text(r[1])
        m = next((n for n, name in enumerate(month_names, start=1) if name.casefold() == month.casefold()), None)
        entered = _text(r[at["AE"]])
        out.append({"row": i, "tutor": teacher, "month": f"{year}-{m:02d}" if (m and year) else None,
                    "paid_on": _day(r[2]), "amount": _amount(r[3]), "paid_from": _text(r[4]) or None,
                    "note": _text(r[at["Z"]]) or None,
                    "app": bool(entered.startswith("App") and APP_MARK.search(entered))})
    summary = {}
    for r in _rows(ws, 6, 55, 33, 45):                                      # AG teacher, AH:AS Jan..Dec
        if _text(r[0]):
            summary[_text(r[0])] = [float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
                                    for v in r[1:13]]
    return out, summary


MONEY_ROWS = {114: "billed", 115: "pay", 116: "bonus", 117: "kept"}      # RECORDS "PER MONTH", AH:AS = Jan..Dec


def _money_summary(ws) -> dict:
    """The Excel's own money per month (RECORDS 114-117): students paid, teachers' pay, bonuses, CapyCourse kept.
    Only when row 114 has its label (a workbook without this block: no check)."""
    out = {}
    for r, row in zip(range(114, 118), _rows(ws, 114, 117, 33, 45)):
        if r == 114 and "students paid" not in _text(row[0]).casefold():
            return {}
        out[MONEY_ROWS[r]] = [float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0
                              for v in row[1:13]]
    return out


def check_money(data: dict) -> list[dict]:
    """The app's rules on the workbook's own rows must give the Excel's own money per month (RECORDS 114-117):
    billed (students paid), teachers' pay, bonuses, CapyCourse kept. Returns the differences; empty = the same."""
    from .tutor_pay import Rules
    if not data.get("money_summary") or not data.get("year"):
        return []
    rules = Rules.from_workbook(data, data.get("rate") or 0)
    sums = {k: [0.0] * 12 for k in MONEY_ROWS.values()}
    for r in data["pay_rows"]:
        if not r["day"] or not r["day"].startswith(str(data["year"])):
            continue
        row = rules.row(r["tutor"], r["kind"], r["student"], r["sessions"], r["price"], r["pay"], r["paid_into"])
        m = int(r["day"][5:7]) - 1
        sums["billed"][m] += row["billed"]
        sums["pay"][m] += row["pay"]
        sums["kept"][m] += row["kept"]
        if (r["kind"] or "").casefold() == "bonus":
            sums["bonus"][m] += row["pay"]
    out = []
    for what, excel in data["money_summary"].items():
        for m, value in enumerate(excel):
            if abs(sums[what][m] - value) > 1:          # 1 rupiah: Excel keeps decimals of NTD amounts
                out.append({"what": what, "month": f"{data['year']}-{m + 1:02d}", "app": sums[what][m],
                            "excel": value})
    return out


def check_pay(data: dict) -> list[dict]:
    """The app's rules on the workbook's own rows must give the Excel's own salary per teacher per month (RECORDS
    Summary). Returns the differences (teacher, month, app, excel); empty = the same."""
    from .tutor_pay import Rules
    if not data.get("summary") or not data.get("year"):
        return []
    rules = Rules.from_workbook(data, data.get("rate") or 0)
    sums: dict[tuple, float] = {}
    for r in data["pay_rows"]:
        if not r["day"] or not r["day"].startswith(str(data["year"])):
            continue
        row = rules.row(r["tutor"], r["kind"], r["student"], r["sessions"], r["price"], r["pay"], r["paid_into"])
        k = (r["tutor"].casefold(), int(r["day"][5:7]))
        sums[k] = sums.get(k, 0) + row["pay"]
    out = []
    for teacher, months in data["summary"].items():
        for m, excel in enumerate(months, start=1):
            app = sums.get((teacher.casefold(), m), 0)
            if abs(app - excel) > 1:                    # 1 rupiah: Excel keeps decimals of NTD amounts
                out.append({"tutor": teacher, "month": f"{data['year']}-{m:02d}", "app": app, "excel": excel})
    return out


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
        if st.get("currency_typed"):                     # 0.13: typed in Setup AA (a dropdown): that one
            continue
        n, ntd = counts.get((st["tutor"].casefold(), st["name"].casefold()), (0, 0))
        if n and ntd * 2 > n:                            # not typed: guessed from the lessons paid into NTD
            st["price_currency"] = "NTD"


# ---------------------------------------------------------------- compare with the app, then write

def plan(db, data: dict) -> dict:
    """What the import would do, per record: new / update / same (nothing is written)."""
    tutors = {r["name"].casefold(): r for r in db.all(
        "SELECT t.*, u.name, u.active FROM tutors t JOIN users u ON u.id = t.user_id")}
    students = {r["id"]: r for r in db.all(
        "SELECT s.*, u.name, COALESCE(NULLIF(s.nickname, ''), u.name) AS nick, u.full_name, u.phone, u.line_id, "
        "tu.name AS tutor_name FROM students s JOIN users u ON u.id = s.user_id "
        "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id")}
    matches = match_courses(db, data["students"], tutor_ids(db))      # 0.17: the same course as the import takes
    rates = {(r["subject"], r["class_type"]): r for r in db.all("SELECT * FROM course_rates")}

    def action(old, new, keys, if_typed=()):
        if old is None:
            return "new"
        same = all((old.get(k) if old.get(k) != "" else None) == new.get(k) for k in keys)
        same = same and all(not new.get(k) or (old.get(k) or "") == new.get(k) for k in if_typed)   # 0.15: Q:S
        return "same" if same else "update"

    out = {"tutors": [], "students": [], "rates": []}
    for t in data["tutors"]:
        out["tutors"].append({**t, "action": action(tutors.get(t["name"].casefold()), t,
                                                    ("slip_name", "active", "admin_fee_free", "bank", "account_number",
                                                     "account_holder", "started_on", "note"))})
    for s, c in zip(data["students"], matches):
        out["students"].append({**s, "action": action(students.get(c["id"]) if c else None, s,
                                                      ("class_type", "price", "admin_fee", "status", "subject", "note",
                                                       "price_currency"), PERSON_FIELDS)})
    for r in data["rates"]:
        out["rates"].append({**r, "action": action(rates.get((r["subject"], r["class_type"])), r,
                                                   ("price", "admin_fee"))})
    for kind in ("tutors", "students", "rates"):
        out[f"n_{kind}"] = {a: sum(x["action"] == a for x in out[kind]) for a in ("new", "update", "same")}
    out["pay"] = pay_plan(db, data)
    out["school"] = school_plan(db, data)
    out["pay_check"] = check_pay(data)
    out["money_check"] = check_money(data)
    return out


PAY_FIELDS = ("day", "kind", "student_name", "sessions", "price", "pay", "paid_into", "note", "received",
              "received_on")
SALARY_FIELDS = ("month", "paid_on", "amount", "paid_from", "note")


def _pay_values(r: dict) -> dict:
    return {"day": r["day"], "kind": r["kind"], "student_name": r["student"], "sessions": r["sessions"],
            "price": r["price"], "pay": r["pay"], "paid_into": r["paid_into"], "note": r["note"],
            "received": r["received"], "received_on": r["received_on"]}


def _same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    return (a if a != "" else None) == (b if b != "" else None)


def pay_plan(db, data: dict) -> dict:
    """The Excel's pay rows and salary payments of its year: new / changed / same / gone (gone = deleted in the
    Excel since the last import; older years are never touched). Rows written by the app are skipped."""
    year = data.get("year")
    out = {"rows": {"new": 0, "update": 0, "same": 0, "gone": 0, "app": 0},
           "salary": {"new": 0, "update": 0, "same": 0, "gone": 0, "app": 0}, "unknown_tutors": []}
    if not year:
        return out
    names = {r["name"].casefold() for r in db.all("SELECT u.name FROM tutors t JOIN users u ON u.id = t.user_id")}
    names |= {t["name"].casefold() for t in data["tutors"]}
    have = {(r["tutor"].casefold(), r["excel_row"]): r for r in db.all(
        "SELECT p.*, u.name AS tutor FROM pay_records p JOIN tutors t ON t.id = p.tutor_id "
        "JOIN users u ON u.id = t.user_id WHERE p.source = 'excel' AND p.excel_year = ?", year)}
    seen = set()
    for r in data.get("pay_rows", []):
        if r["app"]:
            out["rows"]["app"] += 1
            continue
        if r["tutor"].casefold() not in names:
            if r["tutor"] not in out["unknown_tutors"]:
                out["unknown_tutors"].append(r["tutor"])
            continue
        k = (r["tutor"].casefold(), r["row"])
        seen.add(k)
        old = have.get(k)
        new = _pay_values(r)
        out["rows"]["new" if old is None else "same" if all(_same(old[f], new[f]) for f in PAY_FIELDS)
                    else "update"] += 1
    out["rows"]["gone"] = len(set(have) - seen)
    have = {r["excel_row"]: r for r in db.all("SELECT * FROM salary_payments WHERE source = 'excel' "
                                              "AND excel_year = ?", year)}
    seen = set()
    for r in data.get("salary", []):
        if r["app"]:
            out["salary"]["app"] += 1
            continue
        if r["tutor"].casefold() not in names:
            if r["tutor"] not in out["unknown_tutors"]:
                out["unknown_tutors"].append(r["tutor"])
            continue
        seen.add(r["row"])
        old = have.get(r["row"])
        out["salary"]["new" if old is None else "same" if all(_same(old[f], r[f]) for f in SALARY_FIELDS)
                      else "update"] += 1
    out["salary"]["gone"] = len(set(have) - seen)
    return out


def apply_pay(db, data: dict, tutor_id: dict) -> dict:
    """Write the Excel's pay rows and salary payments of its year (source 'excel'): add new ones, update changed
    ones, remove the ones deleted in the Excel (only rows this import itself made, of that same year)."""
    from .db import now_utc
    year = data.get("year")
    if not year:
        return {"rows": 0, "salary": 0}
    courses = {}
    for c in db.all("SELECT s.id, s.tutor_id, u.name FROM students s JOIN users u ON u.id = s.user_id ORDER BY s.id"):
        courses.setdefault((c["tutor_id"], c["name"].casefold()), c["id"])
    have = {(r["tutor_id"], r["excel_row"]): r["id"] for r in db.all(
        "SELECT id, tutor_id, excel_row FROM pay_records WHERE source = 'excel' AND excel_year = ?", year)}
    keep, n = set(), 0
    for r in data.get("pay_rows", []):
        tid = tutor_id.get(r["tutor"].casefold())
        if r["app"] or not tid:
            continue
        values = {**_pay_values(r), "tutor_id": tid, "excel_area": r["area"],
                  "student_id": courses.get((tid, (r["student"] or "").casefold()))}
        k = (tid, r["row"])
        keep.add(k)
        if k in have:
            db.update("pay_records", have[k], values)
        else:
            db.insert("pay_records", {**values, "source": "excel", "excel_year": year, "excel_row": r["row"],
                                      "created_at": now_utc(), "created_by": "import"})
        n += 1
    for k, rid in have.items():
        if k not in keep:
            db.run("DELETE FROM pay_records WHERE id = ? AND source = 'excel'", rid)
    have = {r["excel_row"]: r["id"] for r in db.all(
        "SELECT id, excel_row FROM salary_payments WHERE source = 'excel' AND excel_year = ?", year)}
    keep, m = set(), 0
    for r in data.get("salary", []):
        tid = tutor_id.get(r["tutor"].casefold())
        if r["app"] or not tid or not r["month"]:
            continue
        values = {f: r[f] for f in SALARY_FIELDS}
        values["tutor_id"] = tid
        keep.add(r["row"])
        if r["row"] in have:
            db.update("salary_payments", have[r["row"]], values)
        else:
            db.insert("salary_payments", {**values, "source": "excel", "excel_year": year, "excel_row": r["row"],
                                          "created_at": now_utc(), "created_by": "import"})
        m += 1
    for row, sid in have.items():
        if row not in keep:
            db.run("DELETE FROM salary_payments WHERE id = ? AND source = 'excel'", sid)
    return {"rows": n, "salary": m}


def _expense_key(e: dict) -> tuple:
    return (e["day"], (e["category"] or "").casefold(), (e["what"] or "").casefold(), e["amount"],
            (e["paid_from"] or "").casefold())


def _hours_by_tutor(rows) -> dict:
    out: dict[str, set] = {}
    for teacher, wd, start, end, tz in rows:
        out.setdefault(teacher.casefold(), set()).add((wd, start, end, tz))
    return out


def school_plan(db, data: dict) -> dict:
    """0.10: the teaching hours (per tutor in the Excel's block: the Excel's set replaces the app's) and the
    expenses typed in CAPY EXPENSES (new ones only; one already in the app is not added twice)."""
    have = {_expense_key(e) for e in db.all("SELECT * FROM expenses WHERE COALESCE(removed, 0) = 0")}
    new = [e for e in data.get("expenses", []) if _expense_key(e) not in have]
    app_hours: dict[str, set] = {}
    for h in db.all("SELECT h.*, u.name FROM teaching_hours h JOIN tutors t ON t.id = h.tutor_id "
                    "JOIN users u ON u.id = t.user_id WHERE COALESCE(h.removed, 0) = 0"):
        app_hours.setdefault(h["name"].casefold(), set()).add((h["weekday"], h["start_time"], h["end_time"], h["tz"]))
    changed = [t for t, rows in _hours_by_tutor(data.get("hours", [])).items() if app_hours.get(t, set()) != rows]
    return {"expenses_new": len(new), "expenses_same": len(data.get("expenses", [])) - len(new),
            "hours_tutors": len(changed)}


def apply_school(db, data: dict, tutor_id: dict) -> dict:
    from .db import now_utc
    from .expenses import categories
    have = {_expense_key(e) for e in db.all("SELECT * FROM expenses WHERE COALESCE(removed, 0) = 0")}
    known = {c["name"].casefold() for c in categories(db)}
    n = 0
    for e in data.get("expenses", []):
        if _expense_key(e) in have:
            continue
        if e["category"].casefold() not in known:                  # a category typed in Excel joins the list
            db.insert("expense_categories", {"name": e["category"], "removed": 0})
            known.add(e["category"].casefold())
        db.insert("expenses", {"day": e["day"], "category": e["category"], "what": e["what"], "amount": e["amount"],
                               "paid_from": e["paid_from"], "note": e["note"], "removed": 0, "source": "excel",
                               "excel_year": int(e["day"][:4]), "excel_row": e["row"], "created_at": now_utc(),
                               "created_by": "import"})
        have.add(_expense_key(e))
        n += 1
    m = 0
    for teacher, rows in _hours_by_tutor(data.get("hours", [])).items():
        tid = tutor_id.get(teacher)
        if not tid:
            continue
        current = {(h["weekday"], h["start_time"], h["end_time"], h["tz"]): h["id"] for h in db.all(
            "SELECT * FROM teaching_hours WHERE tutor_id = ? AND COALESCE(removed, 0) = 0", tid)}
        for key, hid in current.items():
            if key not in rows:
                db.run("UPDATE teaching_hours SET removed = 1 WHERE id = ?", hid)
        for wd, start, end, tz in sorted(rows - set(current)):
            db.insert("teaching_hours", {"tutor_id": tid, "weekday": wd, "start_time": start, "end_time": end, "tz": tz,
                                         "removed": 0})
            m += 1
    return {"expenses": n, "hours": m}


PERSON_FIELDS = ("full_name", "phone", "line_id")              # Setup Q:S (0.15)


def person_key(s: dict) -> tuple:
    """Who a Setup row belongs to: one full name = one student (owner, 29 Nov 2026); the nickname when no full name."""
    full = (s.get("full_name") or "").strip()
    return ("full", " ".join(full.casefold().split())) if full else ("nick", s["name"].strip().casefold())


def find_course(db, nickname: str, tid: int | None) -> dict | None:
    """A student course by its nickname (the course's own, else the person's name) and its tutor."""
    return db.one("SELECT s.id, s.user_id FROM students s JOIN users u ON u.id = s.user_id WHERE u.role = 'student' "
                  "AND lower(COALESCE(NULLIF(s.nickname, ''), u.name)) = ? AND " +
                  ("s.tutor_id = ?" if tid else "s.tutor_id IS NULL") + " ORDER BY s.id",
                  nickname.strip().lower(), *([tid] if tid else []))


def tutor_ids(db) -> dict[str, int]:
    return {r["name"].casefold(): r["id"] for r in db.all("SELECT t.id, u.name FROM tutors t JOIN users u ON u.id = t.user_id")}


def match_courses(db, students: list[dict], tutor_id: dict) -> list[dict | None]:
    """For each Setup row: the app's course it is, or None (a new course). A course is its nickname + tutor (0.15);
    0.17 (owner, 2 Dec 2026: two children with the same nickname at the same tutor): when several rows share a
    nickname and tutor, their full names tell them apart: each full name takes the course whose person has it, the
    others the courses left (in sheet order), and a row without one is a new course. Rows that repeat each other (the
    same full name too) are the same course."""
    from .student_names import text_key
    groups: dict[tuple, list[int]] = {}
    for i, s in enumerate(students):
        tid = tutor_id.get(s["tutor"].casefold()) if s.get("tutor") else None
        groups.setdefault((s["name"].strip().lower(), tid), []).append(i)
    out: list[dict | None] = [None] * len(students)
    for (nick, tid), idx in groups.items():
        cands = db.all("SELECT s.id, s.user_id, COALESCE(u.full_name, '') AS full FROM students s "
                       "JOIN users u ON u.id = s.user_id WHERE u.role = 'student' "
                       "AND lower(COALESCE(NULLIF(s.nickname, ''), u.name)) = ? AND " +
                       ("s.tutor_id = ?" if tid else "s.tutor_id IS NULL") + " ORDER BY s.id", nick, *([tid] if tid else []))
        fulls: dict[str, list[int]] = {}
        for i in idx:
            fulls.setdefault(text_key(students[i].get("full_name")), []).append(i)
        if len(fulls) == 1:                               # one row (or rows repeating each other): as before
            for i in idx:
                out[i] = cands[0] if cands else None
            continue
        free, pending = list(cands), []
        for full, rows in fulls.items():
            c = next((c for c in free if full and text_key(c["full"]) == full), None)
            if c:
                free.remove(c)
                for i in rows:
                    out[i] = c
            else:
                pending.append(rows)
        for rows in pending:
            c = free.pop(0) if free else None
            for i in rows:
                out[i] = c
    return out


def move_course(db, course_id: int, from_uid: int, to_uid: int):
    """A course to another person, with the payments for its lessons. A person left without any course hands over the
    rest (payments, reminders, monthly reports shared) and is set inactive with a note; never deleted."""
    from .db import now_utc
    db.update("students", course_id, {"user_id": to_uid})
    db.run("UPDATE payments SET user_id = ? WHERE user_id = ? AND id IN (SELECT pl.payment_id FROM payment_lessons pl "
           "JOIN lessons l ON l.id = pl.lesson_id WHERE l.student_id = ?)", to_uid, from_uid, course_id)
    if not db.value("SELECT COUNT(*) FROM students WHERE user_id = ?", from_uid):
        db.run("UPDATE payments SET user_id = ? WHERE user_id = ?", to_uid, from_uid)
        db.run("UPDATE reminders_sent SET person_id = ? WHERE person_id = ?", to_uid, from_uid)
        db.run("UPDATE monthly_reports_shared SET person_id = ? WHERE person_id = ?", to_uid, from_uid)
        old = db.one("SELECT note FROM users WHERE id = ?", from_uid)
        note = ((old or {}).get("note") or "") + f" [joined into student #{to_uid}: same full name, import {now_utc()[:10]}]"
        db.update("users", from_uid, {"active": 0, "note": note.strip()})


def apply_students(db, students: list[dict], tutor_id: dict) -> set:
    """Write the Setup student rows: persons by full name, courses by nickname + tutor (see person_key)."""
    from .auth import new_code
    from .db import now_utc
    from .student_names import text_key
    resolved: dict[tuple, int] = {}
    claimed: dict[int, tuple] = {}
    touched: set[int] = set()
    matches = match_courses(db, students, tutor_id)       # 0.17: two children with one nickname at one tutor
    made: dict[tuple, dict] = {}                          # new courses of this import (rows repeating each other)
    for s, c in zip(students, matches):
        tid = tutor_id.get(s["tutor"].casefold()) if s.get("tutor") else None
        key = person_key(s)
        row_key = (s["name"].strip().lower(), tid, text_key(s.get("full_name")))
        c = c or made.get(row_key)
        uid = resolved.get(key)
        if uid is None:
            cand = c["user_id"] if c and c["user_id"] not in claimed else None
            if cand is None:
                if key[0] == "full":
                    rows = db.all("SELECT id FROM users WHERE role = 'student' AND lower(trim(full_name)) = ? ORDER BY id",
                                  key[1])
                else:
                    rows = db.all("SELECT id FROM users WHERE role = 'student' AND lower(name) = ? AND "
                                  "COALESCE(full_name, '') = '' ORDER BY id", key[1])
                cand = next((r["id"] for r in rows if r["id"] not in claimed), None)
            if cand is None:
                cand = db.insert("users", {"role": "student", "name": s["name"], "code": new_code(db),
                                           "created_at": now_utc()})
            uid = resolved[key] = cand
            claimed[cand] = key
        person = {k: s[k] for k in PERSON_FIELDS if s.get(k)}      # an empty cell keeps what the app has
        if person:
            db.update("users", uid, person)
        fields = {k: s[k] for k in ("class_type", "price", "admin_fee", "status", "subject", "note", "price_currency")}
        fields.update(tutor_id=tid, nickname=s["name"])
        if c:
            if c["user_id"] != uid:
                move_course(db, c["id"], c["user_id"], uid)
                touched.add(c["user_id"])
                c = {**c, "user_id": uid}
            db.update("students", c["id"], fields)
        else:
            c = {"id": db.insert("students", {**fields, "user_id": uid}), "user_id": uid}
        made[row_key] = c
        touched.add(uid)
    return touched


def rename_plan(db, data: dict) -> list[dict]:
    """0.17 (owner, 2 Dec 2026: Setup row 70 got another child's full name): the courses whose written name this
    import changes (old -> new), with the number of their tutor's Excel lesson rows still written the old way. Those
    rows are renamed by the import (apply_renames) and in the Excel by the next update (name_aliases). Never when the
    old name is still a written name with that tutor."""
    from .student_names import all_written, text_key, written_names
    tids = tutor_ids(db)
    matches = match_courses(db, data["students"], tids)
    rows = [{**s, "id": i, "tutor_id": text_key(s.get("tutor")), "nickname": s["name"]}
            for i, s in enumerate(data["students"])]
    excel = written_names(rows)
    still = {(text_key(s.get("tutor")), text_key(excel[i])) for i, s in enumerate(data["students"])}
    now = all_written(db)
    out, seen = [], set()
    for i, c in enumerate(matches):
        if not c or c["id"] in seen:
            continue
        seen.add(c["id"])
        old, new, tutor = now.get(c["id"]), excel[i], data["students"][i].get("tutor") or ""
        if not old or not new or text_key(old) == text_key(new) or (text_key(tutor), text_key(old)) in still:
            continue
        n = sum(1 for r in data.get("pay_rows", [])
                if text_key(r.get("tutor")) == text_key(tutor) and text_key(r.get("student")) == text_key(old))
        out.append({"course_id": c["id"], "tutor": tutor, "tutor_id": tids.get(tutor.casefold()), "old": old,
                    "new": new, "rows": n})
    return out


def apply_renames(db, renames: list[dict]):
    """The renames of rename_plan, after the pay rows are in: that tutor's Excel lesson rows written with the old
    name get the new one, and the old name is kept (name_aliases) so the next update renames them in the Excel."""
    from .db import now_utc
    from .student_names import all_written, text_key
    for r in renames:
        if r["tutor_id"] and not db.value("SELECT COUNT(*) FROM name_aliases WHERE tutor_id = ? AND lower(old_name) = ? "
                                          "AND course_id = ?", r["tutor_id"], r["old"].lower(), r["course_id"]):
            db.insert("name_aliases", {"tutor_id": r["tutor_id"], "old_name": r["old"], "course_id": r["course_id"],
                                       "at": now_utc()})
    # every name kept from before a correction, at every import (found 2 Dec 2026: a second import of a file still
    # written the old way set 50 lesson rows back to the old name): those rows carry the course's current name
    written = all_written(db)
    for a in db.all("SELECT tutor_id, old_name, course_id FROM name_aliases"):
        new = written.get(a["course_id"])
        if new and text_key(new) != text_key(a["old_name"]):
            db.run("UPDATE pay_records SET student_name = ? WHERE tutor_id = ? AND source = 'excel' "
                   "AND lower(trim(student_name)) = ?", new, a["tutor_id"], a["old_name"].strip().lower())


def regroup_preview(db, data: dict) -> list[dict]:
    """The joins and splits the import would make (for the import note): nicknames that become one student (same full
    name), and one student that becomes several (different full names)."""
    by_key: dict[tuple, set] = {}
    by_person: dict[int, set] = {}
    label: dict[tuple, str] = {}
    rows_of: dict[tuple, list] = {}
    for s, c in zip(data["students"], match_courses(db, data["students"], tutor_ids(db))):
        key = person_key(s)
        label[key] = s.get("full_name") or s["name"]
        rows_of.setdefault(key, []).append(f"{s['name']} ({s.get('tutor') or 'no tutor'})")
        if c:
            by_key.setdefault(key, set()).add(c["user_id"])
            by_person.setdefault(c["user_id"], set()).add(key)
    out = []
    for key, people in by_key.items():
        if len(people) > 1:
            out.append({"section": "Students: one full name = one student", "item": label[key], "kind": "changed",
                        "changes": [["joined", f"{len(people)} students", "one student: " + ", ".join(rows_of[key])]]})
    names = {r["id"]: r["name"] for r in db.all("SELECT id, name FROM users WHERE role = 'student'")}
    for uid, keys in by_person.items():
        if len(keys) > 1:
            out.append({"section": "Students: one full name = one student", "item": names.get(uid, f"#{uid}"),
                        "kind": "changed",
                        "changes": [["split", "one student", f"{len(keys)} students: " + "; ".join(
                            f"{label[k]} = {', '.join(rows_of[k])}" for k in keys)]]})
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
    from .brand import add_logo, logo_id
    if data.get("logo") and not logo_id(db):                  # the Excel slip's logo, while the app has none
        import base64
        db.set_setting("logo_id", add_logo(db, base64.b64decode(data["logo"]), "import", source="excel"))
    from .accounts import upsert_from_excel
    for acc in data.get("accounts", []):
        upsert_from_excel(db, acc["name"], {k: acc.get(k) for k in ("bank", "account_number", "holder", "currency",
                                                                    "opening_balance", "opening_date")})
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
    # Students (0.15, owner 29 Nov 2026): one PERSON per full name (the nickname when no full name is typed), one
    # COURSE per Excel row (nickname + tutor); a course moves to the right person where two nicknames turn out to be
    # one child, or one nickname two children (apply_students). Nothing is deleted.
    renames = rename_plan(db, data)                       # 0.17: before the courses change
    touched = apply_students(db, data["students"], tutor_id)
    from .edit import update_person_active
    for uid in touched:
        if db.value("SELECT COUNT(*) FROM students WHERE user_id = ?", uid):   # a joined person stays inactive
            update_person_active(db, uid)
    known = {r["name"].casefold(): r["id"] for r in db.all("SELECT t.id, u.name FROM tutors t "
                                                           "JOIN users u ON u.id = t.user_id")}
    paid = apply_pay(db, data, known)
    apply_renames(db, renames)                            # 0.17: that tutor's lesson rows follow the new name
    school = apply_school(db, data, known)
    counts = {"tutors": len(data["tutors"]), "students": len(touched), "courses": len(data["students"]),
              "renamed": sum(r["rows"] for r in renames),
              "rates": len(data["rates"]), "pay_rows": paid["rows"], "salary": paid["salary"],
              "expenses": school["expenses"], "hours": school["hours"]}
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "import",
                             "action": "import", "after": str(counts)})
    db.commit()
    return counts
