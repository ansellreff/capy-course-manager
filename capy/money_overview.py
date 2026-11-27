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


def all_rows(db, rules, real_only: bool = False) -> list[dict]:
    """Every pay row of every tutor (tutor_pay.items), flat. real_only: without the practice (made-up) people, as
    in the Excel copy."""
    rows = [r for rows in items(db, rules, "").values() for r in rows]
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


def month_money(db, rules, month: str, today: date) -> dict:
    """Everything the month page shows."""
    rows = all_rows(db, rules)
    mine = [r for r in rows if (r["day"] or "").startswith(month)]
    t = totals(mine)
    first = start_day(db)
    paid = paid_lessons(db, rules)
    got = [x for x in received_rows(rows, paid) if (x["day"] or "").startswith(month)]
    by_account: dict[str, int] = {}
    for x in got:
        by_account[x["account"] or ""] = by_account.get(x["account"] or "", 0) + x["value"]
    # paid in advance: paid lessons not taken place yet at the end of the month (today for this month)
    y, m = int(month[:4]), int(month[5:7])
    month_end = date(y + (m == 12), m % 12 + 1, 1).toordinal() - 1
    upto = min(today, date.fromordinal(month_end)).isoformat()
    ahead = [p for p in paid if p["day"] > upto and (p["paid_at"] or "") <= upto and p["status"] != "cancelled"
             and not p["attendance"]]
    owed_by = owed_per_person([r for r in mine if (r["day"] or "") >= first])
    owed = [r for k, rs in owed_by.items() for r in rs if r["billed"] > 0]
    cutoff = noshow_cutoff(db)
    noshow = db.value("SELECT COUNT(*) FROM lessons WHERE status = 'scheduled' AND attendance IS NULL "
                      "AND COALESCE(pay_status, '') != 'paid' AND day LIKE ? AND start_utc <= ?",
                      month + "%", cutoff) if cutoff else 0
    pays = [p for ps in salary_payments(db, month).values() for p in ps]
    left = sum(s["left"] for tid, mm, s in tutor_months(db, rules) if mm == month and s["left"] > 0)
    practice = practice_ids(db)
    return {**t, "practice_billed": sum(r["billed"] for r in mine if r["tutor_id"] in practice[0]
                                        or r["person_id"] in practice[1]),
            "received": sum(by_account.values()), "by_account": sorted(by_account.items()),
            "ahead": sum(p["value"] for p in ahead), "ahead_n": len(ahead),
            "owed": sum(sum(r["billed"] for r in rs) for rs in owed_by.values()), "owed_n": len(owed),
            "noshow": noshow or 0,
            "salaries_paid": sum(p["amount"] or 0 for p in pays), "still_to_pay": left,
            "before_start": bool(first) and month < first[:7]}


def month_details(db, rules, month: str) -> dict:
    """How the month's numbers add up (owner, 27 Nov 2026: every number can be opened to see where it comes from):
    every row behind 'billed', 'teachers' pay' and 'CapyCourse kept' (lessons, bonuses, corrections; app and Excel),
    per tutor and per subject, and every payment behind 'received' (per account)."""
    rows = all_rows(db, rules)
    mine = sorted((r for r in rows if (r["day"] or "").startswith(month)),
                  key=lambda r: (r["day"] or "", r["student"] or ""))
    names = {t["id"]: t["name"] for t in db.all("SELECT t.id, u.name FROM tutors t JOIN users u ON u.id = t.user_id")}
    tutors: dict = {}
    for r in mine:
        t = tutors.setdefault(r["tutor_id"], {"tutor_id": r["tutor_id"], "name": names.get(r["tutor_id"], "—"),
                                              "rows": []})
        t["rows"].append(r)
    per_tutor = sorted(({**t, **totals(t["rows"])} for t in tutors.values()), key=lambda t: -t["kept"])
    subjects: dict = {}
    for r in mine:
        if has_student(r):
            subjects.setdefault(r["subject"] or "—", []).append(r)
    per_subject = sorted(((s, totals(rs)) for s, rs in subjects.items()), key=lambda x: -x[1]["kept"])
    got = sorted((x for x in received_rows(rows, paid_lessons(db, rules)) if (x["day"] or "").startswith(month)),
                 key=lambda x: (x["day"], x["student"] or ""))
    by_kind: dict = {}
    for r in mine:
        k = "bonus" if is_bonus(r) else ("correction" if (r["kind"] or "").casefold() == "correction" else "lesson")
        s = by_kind.setdefault(k, {"n": 0, "billed": 0, "pay": 0, "kept": 0})
        s.update(n=s["n"] + 1, billed=s["billed"] + r["billed"], pay=s["pay"] + r["pay"], kept=s["kept"] + r["kept"])
    return {"rows": mine, "total": totals(mine), "per_tutor": per_tutor, "per_subject": per_subject,
            "by_kind": by_kind, "received": got, "received_total": sum(x["value"] for x in got),
            "names": names}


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


def per_account(db, rules, year: str, real_only: bool = False) -> list[dict]:
    """RECORDS 125+: per account, money in (received lessons from the start date), money out (salary payments
    paid from it), net."""
    first = start_day(db)
    rows = [r for r in all_rows(db, rules, real_only) if (r["day"] or "").startswith(year)
            and (r["day"] or "") >= first]
    money_in: dict[str, int] = {}
    for r in rows:
        if got_paid(r) and r["billed"]:
            money_in[r["paid_into"] or ""] = money_in.get(r["paid_into"] or "", 0) + r["billed"]
    money_out: dict[str, int] = {}
    counted = real_tutor(db, real_only)
    for tid, ps in salary_payments(db, year).items():
        if not counted(tid):
            continue
        for p in ps:
            if (p["paid_on"] or "") >= first:
                money_out[p["paid_from"] or ""] = money_out.get(p["paid_from"] or "", 0) + (p["amount"] or 0)
    # 0.10: the expenses paid from each account (from the start date, in rupiah), and what is left after them
    from .expenses import rows as expense_rows
    from .money import current_rate
    spent: dict[str, int] = {}
    for e in expense_rows(db, year, current_rate(db, fetch=False)["idr_per_ntd"], real_only):
        if e["day"] >= first and e["paid_from"]:          # cash (no account) is not taken from an account
            spent[e["paid_from"]] = spent.get(e["paid_from"], 0) + e["idr"]
    names = [a["name"] for a in db.all("SELECT name FROM payment_accounts ORDER BY id")]
    names += sorted(n for n in set(money_in) | set(money_out) | set(spent) if n not in names)
    return [{"account": n, "in": money_in.get(n, 0), "out": money_out.get(n, 0),
             "net": money_in.get(n, 0) - money_out.get(n, 0), "spent": spent.get(n, 0),
             "left": money_in.get(n, 0) - money_out.get(n, 0) - spent.get(n, 0)} for n in names
            if n in money_in or n in money_out or n in spent or n]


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
    for s in out.values():
        s["owed"] = max(s["owed"], 0)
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


def sheet_numbers(db, rules, year: str, today: date, rate: float) -> dict:
    """Everything the Excel copy's sheet CAPY BILLED MONEY shows, without the practice people (as the copy).
    received / owed per month follow the sheet's formulas on RECORDS (T = the day received, or ✓)."""
    from .excel_money import serial
    rows = [r for r in all_rows(db, rules, True) if (r["day"] or "").startswith(year)]
    months = [f"{year}-{m:02d}" for m in range(1, 13)]
    first = start_day(db)
    received = {mm: 0 for mm in months}
    owed = {mm: 0 for mm in months}
    for r in rows:
        if got_paid(r) and r["billed"] and (r["received_on"] or "")[:7] in received:
            received[r["received_on"][:7]] += r["billed"]
        if unpaid(r) and (r["day"] or "") >= first:
            owed[r["day"][:7]] += r["billed"]
    accounts = per_account(db, rules, year, True)
    for a in accounts:
        a["net_ntd"] = round(a["net"] / rate, 2) if rate else 0
    people = practice_ids(db)[1]
    ahead = [p for p in paid_lessons(db, rules) if p["person_id"] not in people and p["day"] > today.isoformat()
             and p["status"] != "cancelled" and not p["attendance"]]
    owing_list = owing(db, rules, True)
    for p in owing_list:
        for x in p["lessons"]:
            x["serial"] = serial(x["day"])
    cutoff = noshow_cutoff(db)
    noshow = db.value("SELECT COUNT(*) FROM lessons l JOIN students st ON st.id = l.student_id "
                      "JOIN users u ON u.id = st.user_id WHERE l.status = 'scheduled' AND l.attendance IS NULL "
                      "AND COALESCE(l.pay_status, '') != 'paid' AND l.day LIKE ? AND l.start_utc <= ? "
                      "AND COALESCE(u.is_practice, 0) = 0", year + "%", cutoff) if cutoff else 0
    # 0.9: reminders sent per student (milestone 7) and the students overdue under the payment rule
    from .reminders import overdue
    sent: dict = {}
    for r in db.all("SELECT r.person_id, r.stage, r.sent_at, u.name FROM reminders_sent r "
                    "JOIN users u ON u.id = r.person_id WHERE COALESCE(u.is_practice, 0) = 0 ORDER BY r.id"):
        s = sent.setdefault(r["person_id"], {"name": r["name"], "count": 0})
        s.update(count=s["count"] + 1, stage=r["stage"], last=r["sent_at"][:10])
    late = overdue(db, rules, today)
    names = {r["id"]: r["name"] for r in db.all("SELECT id, name FROM users WHERE role = 'student'")}
    ym = year_money(db, rules, year, True)
    from .expenses import year_view                      # 0.10: part 8, expenses and net income
    ex = year_view(db, year, rate, {mm: ym["table"][mm]["kept"] for mm in ym["months"]}, real_only=True)
    return {"year": year, "made": f"{today.day} {today.strftime('%b %Y')}", "year_money": ym, "expenses": ex,
            "received": received, "owed": owed, "students": per_student(db, rules, year, True),
            "accounts": accounts, "owing": owing_list, "ahead": sum(p["value"] for p in ahead),
            "ahead_n": len(ahead), "noshow": noshow or 0,
            "reminders": sorted(sent.values(), key=lambda s: s["name"].casefold()),
            "overdue": sorted(({"name": names.get(pid, ""), "days": d} for pid, d in late.items() if pid not in people),
                              key=lambda x: -x["days"])}
