"""The money overview (milestone 6, the brief's must-have G2), with the CapyCourse Excel's own rules and words:
CAPYCOURSE RECORDS, block "PER MONTH" (rows 114-122) and money per account (rows 125+).

Per lesson row (tutor_pay.items: app lessons reported Present + the Excel's tutor-area rows + bonuses / corrections):
  billed  = RECORDS O "Student paid"     = 0 for a bonus, else sessions used x price used (NTD x the rate)
  pay     = RECORDS P "Teacher's pay"    (milestone 4)
  kept    = RECORDS Q "CapyCourse keeps" = billed - pay (a bonus counts minus)
Billed counts the lessons that TOOK PLACE in the month (owner Q3a). Lessons paid for but still to come are shown on
their own line, "paid in advance", and become billed in the month they take place (no double counting; the Excel
only has a lesson once it took place). Received = the payments accepted in the month, by the day accepted.
Money in per account = the received lessons' value per "paid into" account from the start date (RECORDS 126+)."""
from datetime import date

from . import schedule
from .payments import noshow_cutoff, sessions_of
from .tutor_pay import BONUS, items, salary_payments, tutor_months

ROW_KEYS = ("billed", "pay", "bonus", "kept", "sessions", "tutors", "students", "salaries_paid", "still_to_pay")


def _once(key, make):
    """Worked out once per page view (a Finance page asks for the same rows several times); outside a request (the
    Excel copy, scripts) every call works it out again."""
    from flask import g, has_request_context
    if not has_request_context():
        return make()
    memo = g.setdefault("_money_once", {})
    if key not in memo:
        memo[key] = make()
    return memo[key]


def all_rows(db, rules, real_only: bool = False) -> list[dict]:
    """Every pay row of every tutor (tutor_pay.items), flat. real_only: without the practice (made-up) people, as
    in the Excel copy."""
    rows = _once(("rows", rules.rate), lambda: [r for rows in items(db, rules, "").values() for r in rows])
    if real_only:
        tutors, people = practice_ids(db)
        rows = [r for r in rows if r["tutor_id"] not in tutors and r["person_id"] not in people]
    return rows


def real_tutor(db, real_only: bool):
    """A test 'is this tutor id counted?' (practice tutors are left out when real_only)."""
    if not real_only:
        return lambda tid: True
    tutors = practice_ids(db)[0]
    return lambda tid: tid not in tutors


def practice_ids(db) -> tuple[set, set]:
    """(practice tutors' ids, practice people's ids): made-up data, never in the Excel; shown as a note."""
    tutors = {r["id"] for r in db.all("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id "
                                      "WHERE COALESCE(u.is_practice, 0) = 1")}
    people = {r["id"] for r in db.all("SELECT id FROM users WHERE COALESCE(is_practice, 0) = 1")}
    return tutors, people


def start_day(db) -> str:
    from .edit import Settings
    return Settings().load(db).get("start_date") or ""


def is_bonus(r) -> bool:
    return (r["kind"] or "").casefold() == BONUS.casefold()


def has_student(r) -> bool:
    return bool(r["student"]) and not is_bonus(r)


def totals(rows: list[dict]) -> dict:
    """RECORDS rows 114-120 for a set of rows."""
    return {"billed": sum(r["billed"] for r in rows), "pay": sum(r["pay"] for r in rows),
            "bonus": sum(r["pay"] for r in rows if is_bonus(r)), "kept": sum(r["kept"] for r in rows),
            "sessions": sum(r["sessions"] for r in rows if has_student(r)),
            "tutors": len({r["tutor_id"] for r in rows if has_student(r) and r["sessions"]}),
            "students": len({(r["person_id"] or r["student"].casefold()) for r in rows if has_student(r)})}


def got_paid(r) -> bool:
    """Paid by the student, by the Excel's rule (RECORDS T): an app lesson paid, or Received ✓ on an Excel row (a
    lesson, or a correction of a student: checked against Excel itself, 27 Nov 2026)."""
    return r["student_paid"] is True or bool(r.get("excel_received"))


def unpaid(r) -> bool:
    """A row the student still has to pay for: a lesson without Received ✓ / not paid in the app; a correction of a
    student (+ or − sessions) counts with it, so a lesson counted once too often lowers what they owe."""
    return has_student(r) and not got_paid(r) and r["billed"] != 0


def owed_per_person(rows: list[dict]) -> dict:
    """{person: their unpaid rows}, only people who owe something in total (a correction can bring it to 0)."""
    out: dict = {}
    for r in rows:
        if unpaid(r):
            out.setdefault(r["person_id"] or r["student"].casefold(), []).append(r)
    return {k: rs for k, rs in out.items() if sum(r["billed"] for r in rs) > 0}


def paid_lessons(db, rules) -> list[dict]:
    """App lessons that are paid (also those still to come), with their value: sessions x price (rupiah)."""
    return _once(("paid", rules.rate), lambda: _paid_lessons(db, rules))


def _paid_lessons(db, rules) -> list[dict]:
    out = []
    for les in db.all("SELECT l.id, l.tutor_id, l.student_id, l.day, l.sessions, l.minutes, l.price, l.paid_at, "
                      "l.paid_into, l.attendance, l.status, l.start_utc, st.user_id AS person_id, u.name AS student "
                      "FROM lessons l JOIN students st ON st.id = l.student_id JOIN users u ON u.id = st.user_id "
                      "WHERE l.pay_status = 'paid'"):
        value = rules.lesson({**les, "sessions": sessions_of(les)})
        out.append({**les, "value": value["billed"]})
    return out


def received_rows(rows: list[dict], paid: list[dict]) -> list[dict]:
    """Money received: Excel rows with Received ✓ (by Received on), app paid lessons (by the day accepted, also
    lessons still to come). Each: day received, account, value."""
    out = [{"day": r["received_on"], "account": r["paid_into"], "value": r["billed"], "student": r["student"]}
           for r in rows if r["source"] == "excel" and got_paid(r) and r["received_on"] and r["billed"]]
    out += [{"day": p["paid_at"], "account": p["paid_into"], "value": p["value"], "student": p["student"]}
            for p in paid if p["paid_at"]]
    return out


def period_end(prefix: str, today: date) -> str:
    """The last day of a month ('2026-11') or a year ('2026'), or today when that comes first."""
    if len(prefix) == 4:
        last = date(int(prefix), 12, 31)
    else:
        y, m = int(prefix[:4]), int(prefix[5:7])
        last = date.fromordinal(date(y + (m == 12), m % 12 + 1, 1).toordinal() - 1)
    return min(today, last).isoformat()


def received_in(db, rules, prefix: str, rows: list | None = None) -> list[dict]:
    """Cash received in a month or a year (RECORDS T): every payment, oldest first."""
    rows = all_rows(db, rules) if rows is None else rows
    return sorted((x for x in received_rows(rows, paid_lessons(db, rules)) if (x["day"] or "").startswith(prefix)),
                  key=lambda x: (x["day"], x["student"] or ""))


def prepaid(db, rules, prefix: str, today: date) -> list[dict]:
    """Prepaid: lessons paid by the end of the period (today for the running one) that had not taken place yet."""
    upto = period_end(prefix, today)
    return [p for p in paid_lessons(db, rules) if p["day"] > upto and (p["paid_at"] or "") <= upto
            and p["status"] != "cancelled" and not p["attendance"]]


def noshows(db, prefix: str) -> int:
    """Unpaid no-shows: lessons of the period still scheduled, not reported and not paid after the no-show moment."""
    cutoff = noshow_cutoff(db)
    return (db.value("SELECT COUNT(*) FROM lessons WHERE status = 'scheduled' AND attendance IS NULL "
                     "AND COALESCE(pay_status, '') != 'paid' AND day LIKE ? AND start_utc <= ?",
                     prefix + "%", cutoff) or 0) if cutoff else 0


def by_account(items: list[dict]) -> list[tuple[str, int]]:
    out: dict[str, int] = {}
    for x in items:
        out[x["account"] or ""] = out.get(x["account"] or "", 0) + x["value"]
    return sorted(out.items())


def period_money(db, rules, prefix: str, today: date) -> dict:
    """The key figures of a month ('2026-11') or a year ('2026'): the income statement lines (RECORDS 114-122),
    cash received per account, outstanding, prepaid, unpaid no-shows."""
    rows = all_rows(db, rules)
    mine = [r for r in rows if (r["day"] or "").startswith(prefix)]
    t = totals(mine)
    first = start_day(db)
    got = received_in(db, rules, prefix, rows)
    ahead = prepaid(db, rules, prefix, today)
    owed_by = owed_per_person([r for r in mine if (r["day"] or "") >= first])
    owed = [r for k, rs in owed_by.items() for r in rs if r["billed"] > 0]
    pays = [p for ps in salary_payments(db, prefix).values() for p in ps]
    left = sum(s["left"] for tid, mm, s in tutor_months(db, rules) if mm.startswith(prefix) and s["left"] > 0)
    practice = practice_ids(db)
    return {**t, "practice_billed": sum(r["billed"] for r in mine if r["tutor_id"] in practice[0]
                                        or r["person_id"] in practice[1]),
            "received": sum(x["value"] for x in got), "by_account": by_account(got),
            "ahead": sum(p["value"] for p in ahead), "ahead_n": len(ahead),
            "owed": sum(sum(r["billed"] for r in rs) for rs in owed_by.values()), "owed_n": len(owed),
            "noshow": noshows(db, prefix),
            "salaries_paid": sum(p["amount"] or 0 for p in pays), "still_to_pay": left,
            "before_start": bool(first) and prefix < first[:len(prefix)]}


def breakdown(db, rules, prefix: str) -> dict:
    """Where revenue, tutor fees and gross profit of a month or a year come from (owner, 27 Nov 2026: every number
    opens to show its source): every row (lessons, bonuses, corrections; app and Excel), per kind, per tutor and per
    subject, with the Excel's own rules (RECORDS O, P, Q)."""
    mine = sorted((r for r in all_rows(db, rules) if (r["day"] or "").startswith(prefix)),
                  key=lambda r: (r["day"] or "", r["student"] or ""))
    names = {t["id"]: t["name"] for t in db.all("SELECT t.id, u.name FROM tutors t JOIN users u ON u.id = t.user_id")}
    tutors: dict = {}
    for r in mine:
        t = tutors.setdefault(r["tutor_id"], {"tutor_id": r["tutor_id"], "name": names.get(r["tutor_id"], "—"),
                                              "rows": []})
        t["rows"].append(r)
    per_tutor = sorted(({**t, **totals(t["rows"])} for t in tutors.values()), key=lambda t: -t["billed"])
    subjects: dict = {}
    for r in mine:
        if has_student(r):
            subjects.setdefault(r["subject"] or "—", []).append(r)
    per_subject = sorted(((s, totals(rs)) for s, rs in subjects.items()), key=lambda x: -x[1]["billed"])
    by_kind: dict = {}
    for r in mine:
        k = "bonus" if is_bonus(r) else ("correction" if (r["kind"] or "").casefold() == "correction" else "lesson")
        s = by_kind.setdefault(k, {"n": 0, "billed": 0, "pay": 0, "kept": 0})
        s.update(n=s["n"] + 1, billed=s["billed"] + r["billed"], pay=s["pay"] + r["pay"], kept=s["kept"] + r["kept"])
    return {"rows": mine, "total": totals(mine), "per_tutor": per_tutor, "per_subject": per_subject,
            "by_kind": by_kind}


def receivables(db, rules, today: date, prefix: str = "") -> dict:
    """Outstanding per student (lessons that took place from the start date, not paid), with each lesson's age in
    days and the age buckets 0-7, 8-30, over 30 days. prefix: only lessons of that month / year ('' = all)."""
    people = []
    for p in owing(db, rules):
        lessons = [x for x in p["lessons"] if (x["day"] or "").startswith(prefix)]
        if not lessons or sum(x["value"] for x in lessons) <= 0:
            continue
        for x in lessons:
            x["age"] = (today - date.fromisoformat(x["day"])).days
        people.append({**p, "lessons": lessons, "amount": sum(x["value"] for x in lessons),
                       "oldest": max(x["age"] for x in lessons)})
    buckets = {"0_7": 0, "8_30": 0, "31": 0}
    for p in people:
        for x in p["lessons"]:
            buckets["0_7" if x["age"] <= 7 else "8_30" if x["age"] <= 30 else "31"] += x["value"]
    people.sort(key=lambda p: -p["oldest"])
    return {"people": people, "total": sum(p["amount"] for p in people), "buckets": buckets,
            "oldest": max((p["oldest"] for p in people), default=0)}


def year_money(db, rules, year: str, real_only: bool = False) -> dict:
    """The 12 months like RECORDS 114-122, and billed / sessions per subject."""
    rows = [r for r in all_rows(db, rules, real_only) if (r["day"] or "").startswith(year)]
    months = [f"{year}-{m:02d}" for m in range(1, 13)]
    counted = real_tutor(db, real_only)
    pays = {tid: ps for tid, ps in salary_payments(db, year).items() if counted(tid)}
    left = {}
    for tid, mm, s in tutor_months(db, rules):
        if mm.startswith(year) and s["left"] > 0 and counted(tid):
            left[mm] = left.get(mm, 0) + s["left"]
    table = {}
    for mm in months:
        t = totals([r for r in rows if r["day"].startswith(mm)])
        t["salaries_paid"] = sum(p["amount"] or 0 for ps in pays.values() for p in ps if p["month"] == mm)
        t["still_to_pay"] = left.get(mm, 0)
        table[mm] = t
    year_total = totals(rows)                       # tutors / students: counted once over the year
    year_total["salaries_paid"] = sum(table[mm]["salaries_paid"] for mm in months)
    year_total["still_to_pay"] = sum(table[mm]["still_to_pay"] for mm in months)
    subjects: dict[str, dict] = {}
    for r in rows:
        if has_student(r):
            s = subjects.setdefault(r["subject"] or "—", {mm: 0 for mm in months} | {"total": 0, "sessions": 0})
            s[r["day"][:7]] += r["billed"]
            s["total"] += r["billed"]
            s["sessions"] += r["sessions"]
    return {"months": months, "table": table, "total": year_total, "subjects": sorted(subjects.items())}


def in_the_excel(p: dict) -> bool:
    """Is this paid app lesson in the Excel's RECORDS? Only lessons reported Present go into the tutors' areas (like
    excel_export.app_data); a prepaid lesson still to come, or one not taught, is only in the app."""
    return p["attendance"] == "present" and p["status"] != "cancelled" and bool(p["tutor_id"])


def account_moves(db, rules, real_only: bool = False) -> tuple[dict, list[dict]]:
    """Every movement of money in or out of a payment account, once: deposits = cash received into it (what the
    Excel's RECORDS holds, and paid app lessons not in RECORDS yet), withdrawals = salaries paid from it and operating
    expenses paid from it. -> (the accounts by name, the moves: account, day, kind in_excel / in_app / out / spent,
    value in rupiah). Cash (no account) is not an account's money."""
    from .expenses import rows as expense_rows

    def make():
        people = practice_ids(db)[1] if real_only else set()
        accounts = {a["name"]: a for a in db.all("SELECT * FROM payment_accounts ORDER BY id")}
        moves = []
        rows = all_rows(db, rules, real_only)
        for x in received_rows([r for r in rows if r["source"] == "excel"], []):
            if x["account"]:
                moves.append({"account": x["account"], "day": (x["day"] or "")[:10], "kind": "in_excel",
                              "value": x["value"]})
        for pl in paid_lessons(db, rules):
            if pl["paid_into"] and pl["paid_at"] and pl["person_id"] not in people:
                moves.append({"account": pl["paid_into"], "day": pl["paid_at"][:10],
                              "kind": "in_excel" if in_the_excel(pl) else "in_app", "value": pl["value"]})
        counted = real_tutor(db, real_only)
        for tid, ps in salary_payments(db, "").items():
            if counted(tid):
                for x in ps:
                    if x["paid_from"]:
                        moves.append({"account": x["paid_from"], "day": (x["paid_on"] or "")[:10], "kind": "out",
                                      "value": x["amount"] or 0})
        for e in expense_rows(db, "", rules.rate, real_only):
            if e["paid_from"]:
                moves.append({"account": e["paid_from"], "day": e["day"], "kind": "spent", "value": e["idr"]})
        return accounts, moves
    return _once(("moves", rules.rate, real_only), make)


def per_account(db, rules, real_only: bool = False, until: str | None = None, moves=None) -> list[dict]:
    """The ACTUAL balance of each account (owner, 27 Nov 2026: "keep track of my real balance in my bank account"; 28
    Nov 2026: the words of the owner's BANK ACCOUNT sheet): the starting balance typed for a date (in the account's
    currency) + total deposits after that date (cash received into it) − total withdrawals (salaries paid from it,
    operating expenses paid from it) = the current balance, in rupiah and in the account's currency. Without a
    starting balance: from 0 on the start date (like RECORDS rows 125+). until: the balance at the end of that day
    (the month-end table); None = everything (today). Deposits are split into what the Excel's RECORDS holds and what
    only the app knows (paid lessons not taught yet), so the Excel copy can show the same balance (CAPY FINANCE part
    1)."""
    rate = rules.rate
    first = start_day(db)
    accounts, moves = moves or account_moves(db, rules, real_only)

    def since(name):
        return (accounts.get(name) or {}).get("opening_date") or first or ""
    sums: dict[str, dict] = {}
    for m in moves:
        if m["day"] >= since(m["account"]) and (until is None or m["day"] <= until):
            box = sums.setdefault(m["account"], {"in_excel": 0, "in_app": 0, "out": 0, "spent": 0})
            box[m["kind"]] += m["value"]
    names = list(accounts) + sorted(n for n in {m["account"] for m in moves} if n not in accounts)
    out = []
    for n in names:
        a = accounts.get(n) or {}
        x = sums.get(n, {"in_excel": 0, "in_app": 0, "out": 0, "spent": 0})
        if not a and not any(x.values()):
            continue
        cur = a.get("currency") or "IDR"
        opening = a.get("opening_balance")
        opening_idr = round((opening or 0) * rate) if cur == "NTD" else (opening or 0)
        total_in = x["in_excel"] + x["in_app"]
        balance_idr = opening_idr + total_in - x["out"] - x["spent"]
        out.append({"account": n, "id": a.get("id"), "active": a.get("active", 1), "currency": cur,
                    "opening": opening, "opening_idr": opening_idr, "opening_date": a.get("opening_date"),
                    "since": since(n), "in_excel": x["in_excel"], "in_app": x["in_app"], "in": total_in,
                    "out": x["out"], "spent": x["spent"], "withdrawals": x["out"] + x["spent"],
                    "balance_idr": balance_idr,
                    "balance": round(balance_idr / rate, 2) if cur == "NTD" and rate else balance_idr})
    return [x for x in out if x["active"] or x["in"] or x["out"] or x["spent"] or x["opening"]]


def month_end_balances(db, rules, year: str, today: date, real_only: bool = False) -> dict:
    """The balance of each account at the end of each month of the year (the owner's BANK ACCOUNT sheet: "balance at
    the end of each month"): None before the account's starting date and for months still to come. -> {"months":
    [YYYY-MM ...], "accounts": [{account, currency, balances: {YYYY-MM: value in the account's currency or None}}]}."""
    import calendar
    months = [f"{year}-{m:02d}" for m in range(1, 13)]
    rows: dict[str, dict] = {}
    moves = account_moves(db, rules, real_only)          # worked out once for the 12 months
    for mm in months:
        y, m = int(mm[:4]), int(mm[5:])
        end = f"{mm}-{calendar.monthrange(y, m)[1]:02d}"
        for a in per_account(db, rules, real_only, until=end, moves=moves):
            r = rows.setdefault(a["account"], {"account": a["account"], "currency": a["currency"], "balances": {},
                                               "in_app": {}})
            r["balances"][mm] = None if (f"{mm}-01" > today.isoformat() or end < (a["since"] or "")) else a["balance"]
            r["in_app"][mm] = a["in_app"]                 # the Excel's month-end formula adds it as a number
    return {"months": months, "accounts": list(rows.values())}


def per_student(db, rules, prefix: str, real_only: bool = False) -> list[dict]:
    """Per student (person): lessons taken place, sessions, billed, paid, still owed (from the start date)."""
    first = start_day(db)
    out: dict = {}
    for r in all_rows(db, rules, real_only):
        if not has_student(r) or not (r["day"] or "").startswith(prefix):
            continue
        k = r["person_id"] or r["student"].casefold()
        s = out.setdefault(k, {"person_id": r["person_id"], "name": r["student"], "lessons": 0, "sessions": 0,
                               "billed": 0, "paid": 0, "owed": 0})
        s["lessons"] += (r["kind"] or "").casefold() != "correction"
        s["sessions"] += r["sessions"]
        s["billed"] += r["billed"]
        if got_paid(r):
            s["paid"] += r["billed"]
        elif unpaid(r) and (r["day"] or "") >= first:
            s["owed"] += r["billed"]
    full = {r["id"]: r["full_name"].strip() for r in db.all(
        "SELECT id, full_name FROM users WHERE role = 'student' AND COALESCE(trim(full_name), '') <> ''")}
    for s in out.values():
        s["owed"] = max(s["owed"], 0)
        if full.get(s["person_id"]):                     # 0.15: one full name = one student, also in the Excel's
            s["name"] = full[s["person_id"]]             # RECORDS (lesson rows written with the full name)
    return sorted(out.values(), key=lambda s: (-s["owed"], s["name"].casefold()))


def owing(db, rules, real_only: bool = False) -> list[dict]:
    """Who still owes: lessons that took place from the start date and are not paid, per person, oldest first."""
    first = start_day(db)
    names = {t["id"]: t["name"] for t in db.all("SELECT t.id, u.name FROM tutors t JOIN users u ON u.id = t.user_id")}
    out: dict = {}
    for k, rows in owed_per_person([r for r in all_rows(db, rules, real_only)
                                    if (r["day"] or "") >= first]).items():
        s = out.setdefault(k, {"person_id": rows[0]["person_id"], "name": rows[0]["student"], "lessons": [],
                               "amount": 0})
        for r in rows:
            s["lessons"].append({"day": r["day"], "tutor": names.get(r["tutor_id"], ""), "subject": r["subject"],
                                 "value": r["billed"], "source": r["source"], "id": r["id"], "kind": r["kind"]})
            s["amount"] += r["billed"]
    for s in out.values():
        s["lessons"].sort(key=lambda x: x["day"])
        if s["person_id"]:
            u = db.one("SELECT phone, lang FROM users WHERE id = ?", s["person_id"]) or {}
            s["phone"], s["lang"] = u.get("phone"), u.get("lang")
    return sorted(out.values(), key=lambda s: s["lessons"][0]["day"])


def today_of(tz: str) -> date:
    return schedule.today_in(tz)


def sheet_numbers(db, rules, year: str, today: date, rate: float, real_only: bool = True) -> dict:
    """Everything the Excel copy's sheet CAPY FINANCE shows: without the practice people (the real copy), or with
    them (real_only False: the practice copy the owner can download to try the Excel). Cash received / outstanding per
    month follow the sheet's formulas on RECORDS (T = the day received, or ✓)."""
    from .excel_money import serial
    rows = [r for r in all_rows(db, rules, real_only) if (r["day"] or "").startswith(year)]
    months = [f"{year}-{m:02d}" for m in range(1, 13)]
    first = start_day(db)
    received = {mm: 0 for mm in months}
    owed = {mm: 0 for mm in months}
    for r in rows:
        if got_paid(r) and r["billed"] and (r["received_on"] or "")[:7] in received:
            received[r["received_on"][:7]] += r["billed"]
        if unpaid(r) and (r["day"] or "") >= first:
            owed[r["day"][:7]] += r["billed"]
    accounts = per_account(db, rules, real_only)
    month_end = month_end_balances(db, rules, year, today, real_only)     # 0.13: CAPY FINANCE part 1
    people = practice_ids(db)[1] if real_only else set()
    ahead = [p for p in paid_lessons(db, rules) if p["person_id"] not in people and p["day"] > today.isoformat()
             and p["status"] != "cancelled" and not p["attendance"]]
    owing_list = owing(db, rules, real_only)
    for p in owing_list:
        for x in p["lessons"]:
            x["serial"] = serial(x["day"])
    cutoff = noshow_cutoff(db)
    noshow = db.value("SELECT COUNT(*) FROM lessons l JOIN students st ON st.id = l.student_id "
                      "JOIN users u ON u.id = st.user_id WHERE l.status = 'scheduled' AND l.attendance IS NULL "
                      "AND COALESCE(l.pay_status, '') != 'paid' AND l.day LIKE ? AND l.start_utc <= ? "
                      + ("AND COALESCE(u.is_practice, 0) = 0" if real_only else ""), year + "%", cutoff) if cutoff else 0
    # 0.9: reminders sent per student (milestone 7) and the students overdue under the payment rule
    from .reminders import overdue
    sent: dict = {}
    for r in db.all("SELECT r.person_id, r.stage, r.sent_at, u.name FROM reminders_sent r "
                    "JOIN users u ON u.id = r.person_id WHERE " + ("COALESCE(u.is_practice, 0) = 0" if real_only
                                                                    else "1 = 1") + " ORDER BY r.id"):
        s = sent.setdefault(r["person_id"], {"name": r["name"], "count": 0})
        s.update(count=s["count"] + 1, stage=r["stage"], last=r["sent_at"][:10])
    late = overdue(db, rules, today)
    names = {r["id"]: r["name"] for r in db.all("SELECT id, name FROM users WHERE role = 'student'")}
    ym = year_money(db, rules, year, real_only)
    from .expenses import year_view                      # 0.10: part 8, expenses and net income
    ex = year_view(db, year, rate, {mm: ym["table"][mm]["kept"] for mm in ym["months"]}, real_only=real_only)
    return {"year": year, "made": f"{today.day} {today.strftime('%b %Y')}", "today": today.isoformat(),
            "year_money": ym, "expenses": ex,
            "received": received, "owed": owed, "students": per_student(db, rules, year, real_only), "practice": not real_only,
            "accounts": accounts, "month_end": month_end, "owing": owing_list, "ahead": sum(p["value"] for p in ahead),
            "ahead_n": len(ahead), "noshow": noshow or 0,
            "reminders": sorted(sent.values(), key=lambda s: s["name"].casefold()),
            "overdue": sorted(({"name": names.get(pid, ""), "days": d} for pid, d in late.items() if pid not in people),
                              key=lambda x: -x["days"])}
