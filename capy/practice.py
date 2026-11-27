"""Starting course rates (the CapyCourse rates from the Excel, Setup AK:AN), and PRACTICE DATA for testing.

Practice data (owner, 27 Nov 2026: "create fictional payment and lessons ... I need to test this feature"):
made-up tutors and students, all marked users.is_practice = 1, with ~18 lessons in the recent weeks and payment
proofs in every state. They are never written into the Excel copy (capy/excel_export.py), carry a "Practice" badge,
and `remove_practice_data` deletes exactly them (and only them) in one step."""
import os
from datetime import date, timedelta

from .auth import new_code
from .db import now_utc

COURSE_RATES = [("English", "Private", 45000, 5000), ("English", "Group", 45000, 5000), ("English", "Kids", 55000, 5000),
                ("Mandarin", "Private", 55000, 5000), ("Mandarin", "Group", 100000, 5000),   # 5,000: owner, Q5
                ("Mandarin", "Kids", 65000, 5000), ("Mentoring", "Private", 50000, 5000)]


def add_course_rates(db):
    for subject, class_type, price, admin in COURSE_RATES:
        db.run("INSERT INTO course_rates (subject, class_type, price, admin_fee) VALUES (?, ?, ?, ?) "
               "ON CONFLICT (subject, class_type) DO NOTHING", subject, class_type, price, admin)
    db.commit()


# ---------------------------------------------------------------- practice data

PRACTICE_TUTORS = [("Practice Tutor Maya", "English", 0), ("Practice Tutor Rio", "Mandarin", 0)]
# person, [(tutor index, subject, class type, own price, currency)]
PRACTICE_STUDENTS = [
    ("Practice Student Andi", [(0, "English", "Private", None, "IDR")]),
    ("Practice Student Bella", [(0, "English", "Kids", None, "IDR")]),
    ("Practice Student Cahya", [(0, "English", "Private", None, "IDR"), (1, "Mandarin", "Group", None, "IDR")]),
    ("Practice Student Dimas", [(0, "English", "Private", None, "IDR")]),
    ("Practice Student Eka", [(1, "Mandarin", "Private", None, "IDR")]),
    ("Practice Student Fajar", [(0, "English", "Private", 400, "NTD")]),
]
# (student, course no., day from today, time, minutes, attendance, pay, proof, extra)
#  pay: confirmed / pending / rejected / hand / unpaid ; proof: the proof group (lessons sharing a proof) or None
PRACTICE_LESSONS = [
    ("Andi", 0, -13, "16:00", 60, "present", "confirmed", "a1", {}),
    ("Andi", 0, -6, "16:00", 60, "present", "confirmed", "a2", {}),
    ("Andi", 0, -2, "16:00", 60, None, "confirmed", "a3", {}),                       # paid, still to report
    ("Bella", 0, -12, "15:00", 60, "present", "hand", None, {"pay_note": "Proof sent by WhatsApp (practice)"}),
    ("Bella", 0, -5, "15:00", 60, "absent", "confirmed", "b1", {}),
    ("Cahya", 0, -11, "17:00", 60, "present", "confirmed", "c1", {}),
    ("Cahya", 1, -10, "18:00", 120, "present", "confirmed", "c2", {"sessions": 2}),   # a 2-hour group lesson
    ("Dimas", 0, -9, "16:30", 60, None, "unpaid", None, {}),                          # No show · not paid
    ("Dimas", 0, -4, "16:30", 60, None, "unpaid", None, {"status": "cancelled"}),
    ("Eka", 0, -8, "19:00", 60, "present", "confirmed", "e1", {"substitute": 0}),     # Maya stands in for Rio
    ("Fajar", 0, -7, "10:00", 60, "present", "confirmed", "f1", {}),                   # pays in NT$
    ("Andi", 0, 1, "16:00", 60, None, "pending", "a4", {}),
    ("Bella", 0, 2, "15:00", 60, None, "pending", "b2", {}),                          # one proof for two lessons
    ("Bella", 0, 5, "15:00", 60, None, "pending", "b2", {}),
    ("Cahya", 1, 3, "18:00", 60, None, "rejected", "c3", {}),
    ("Dimas", 0, 2, "16:30", 60, None, "unpaid", None, {"reply": "declined"}),
    ("Eka", 0, 4, "19:00", 60, None, "hand", None, {"pay_note": "Paid in cash at the office (practice)"}),
    ("Fajar", 0, 6, "10:00", 60, None, "pending", "f2", {"pdf": True}),
]


def add_practice_data(db, proof_file, today: date | None = None) -> dict:
    """proof_file(text_lines, pdf: bool) -> (file name, file type): makes one made-up proof (see
    scripts/add_practice_data.py). Returns counts."""
    from . import schedule
    from .payments import amounts, total
    if db.value("SELECT COUNT(*) FROM users WHERE is_practice = 1"):
        raise ValueError("practice data is already there: remove it first")
    today = today or schedule.today_in("+7")
    admin = db.one("SELECT * FROM users WHERE role = 'admin' ORDER BY id LIMIT 1")
    accounts = [a["name"] for a in db.all("SELECT name FROM payment_accounts WHERE active = 1 ORDER BY id")]
    tutor_ids = []
    for name, subject, free in PRACTICE_TUTORS:
        uid = db.insert("users", {"role": "tutor", "name": name, "code": new_code(db), "is_practice": 1,
                                  "created_at": now_utc()})
        tid = db.insert("tutors", {"user_id": uid, "slip_name": name, "admin_fee_free": free, "bank": "BCA",
                                   "account_number": "0000000000", "account_holder": name,
                                   "started_on": (today - timedelta(days=90)).isoformat()})
        db.insert("tutor_courses", {"tutor_id": tid, "subject": subject})
        tutor_ids.append(tid)
    people, courses = {}, {}
    for name, rows in PRACTICE_STUDENTS:
        short = name.rsplit(" ", 1)[1]
        uid = db.insert("users", {"role": "student", "name": name, "code": new_code(db), "is_practice": 1,
                                  "level": "SMA 1",
                                  "created_at": now_utc()})
        people[short] = uid
        for i, (t, subject, class_type, price, cur) in enumerate(rows):
            courses[(short, i)] = db.insert("students", {
                "user_id": uid, "tutor_id": tutor_ids[t], "subject": subject, "class_type": class_type,
                "price": price, "price_currency": cur, "status": "active",
                "start_date": (today - timedelta(days=30)).isoformat()})
    groups: dict[str, list] = {}
    n_lessons = 0
    for short, ci, offset, at, minutes, attendance, pay, proof, extra in PRACTICE_LESSONS:
        cid = courses[(short, ci)]
        day = (today + timedelta(days=offset)).isoformat()
        tutor = tutor_ids[extra["substitute"]] if "substitute" in extra else \
            db.value("SELECT tutor_id FROM students WHERE id = ?", cid)
        lesson = {"student_id": cid, "tutor_id": tutor, "day": day, "start_time": at, "minutes": minutes,
                  "tz": "+7", "start_utc": schedule.to_utc(day, at, "+7"), "status": extra.get("status", "scheduled"),
                  "edited": 1, "reply": extra.get("reply"), "pay_note": extra.get("pay_note")}
        if attendance:
            lesson.update({"attendance": attendance, "sessions": extra.get("sessions", 1),
                           "topic": "Practice lesson", "reported_at": now_utc(), "reported_by": "practice"})
        if pay == "hand":
            lesson.update({"pay_status": "paid", "paid_how": "hand", "paid_at": day,
                           "paid_into": accounts[0] if accounts else None})
        lid = db.insert("lessons", lesson)
        n_lessons += 1
        if proof:
            groups.setdefault(proof, []).append((lid, pay, extra.get("pdf", False), short, offset))
    n_payments = 0
    for proof, items in groups.items():
        lessons = schedule.lessons(db, "l.id IN (" + ",".join(str(i[0]) for i in items) + ")")
        amount, currency = total(amounts(db, lessons, 500.0), 500.0)
        pay, pdf, short, offset = items[0][1], items[0][2], items[0][3], items[0][4]
        sent = today + timedelta(days=min(offset, 0) - 1)
        name, kind = proof_file([f"PRACTICE / LATIHAN · Transfer receipt", f"From: Practice Student {short}",
                                 f"To: {accounts[0] if accounts else 'Capy Course'}",
                                 f"Amount: {'NT$' if currency == 'NTD' else 'Rp'} {amount:,}",
                                 f"Date: {sent.strftime('%d %b %Y')}"], pdf)
        status = {"confirmed": "confirmed", "rejected": "rejected"}.get(pay, "pending")
        pid = db.insert("payments", {
            "user_id": people[short], "amount": amount, "currency": currency, "file": name, "file_type": kind,
            "note": "Practice transfer", "sent_at": f"{sent.isoformat()}T03:00:00+00:00", "status": status,
            "checked_by": admin["name"] if status != "pending" else None,
            "checked_at": f"{sent.isoformat()}T05:00:00+00:00" if status != "pending" else None,
            "paid_into": (accounts[0] if accounts else None) if status == "confirmed" else None,
            "reason": "The amount is not the lesson price (practice)" if status == "rejected" else None})
        n_payments += 1
        for lid, *_ in items:
            db.insert("payment_lessons", {"payment_id": pid, "lesson_id": lid})
            if status == "confirmed":
                db.update("lessons", lid, {"pay_status": "paid", "paid_how": "proof", "payment_id": pid,
                                           "paid_at": sent.isoformat(), "paid_into": accounts[0] if accounts else None})
            elif status == "pending":
                db.update("lessons", lid, {"pay_status": "pending", "payment_id": pid})
    add_practice_pay(db, today)
    add_practice_extras(db, today)
    db.insert("change_log", {"at": now_utc(), "user_id": admin["id"], "who": f"{admin['name']} (by Claude)",
                             "entity": "practice", "action": "practice_added",
                             "after": f"{len(people)} students, {n_lessons} lessons, {n_payments} proofs"})
    db.commit()
    return {"tutors": len(tutor_ids), "students": len(people), "courses": len(courses), "lessons": n_lessons,
            "payments": n_payments}


def add_practice_pay(db, today: date) -> int:
    """Tutors' pay for the practice tutors (milestone 4): a bonus, a correction and a salary payment that pays part
    of a month. Also for practice data made before milestone 4 (only once)."""
    tutors = [r["id"] for r in db.all("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id "
                                      "WHERE u.is_practice = 1 ORDER BY t.id")]
    if len(tutors) < 2 or db.value("SELECT COUNT(*) FROM pay_records WHERE tutor_id IN (?, ?)", *tutors[:2]):
        return 0
    cahya = db.value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.is_practice = 1 "
                     "AND u.name = 'Practice Student Cahya' AND s.tutor_id = ?", tutors[1])
    account = db.value("SELECT name FROM payment_accounts WHERE active = 1 ORDER BY id LIMIT 1")
    day = (today - timedelta(days=3)).isoformat()
    db.insert("pay_records", {"tutor_id": tutors[0], "day": day, "kind": "Bonus", "pay": 50000,
                              "note": "Onboarding bonus (practice)", "source": "app", "created_at": now_utc(),
                              "created_by": "practice"})
    db.insert("pay_records", {"tutor_id": tutors[1], "day": day, "kind": "Correction", "student_id": cahya,
                              "student_name": "Practice Student Cahya" if cahya else None, "sessions": -1 if cahya else None,
                              "pay": None if cahya else -10000, "note": "One session too many reported (practice)",
                              "source": "app", "created_at": now_utc(), "created_by": "practice"})
    db.insert("salary_payments", {"tutor_id": tutors[0], "month": (today - timedelta(days=13)).isoformat()[:7],
                                  "paid_on": today.isoformat(), "amount": 40000, "paid_from": account,
                                  "note": "Practice salary payment (part)", "source": "app", "created_at": now_utc(),
                                  "created_by": "practice"})
    return 3


# 0.10 (owner, 27 Nov 2026: "make a fictional practice data also for the lesson report and expenses"): made-up
# lesson reports, expenses and teaching hours, all marked practice, never in the Excel copy, removed with the rest
PRACTICE_REPORTS = {
    "English": [("Simple past tense: regular and irregular verbs", "Workbook page 12, exercises 1-5",
                 "Good progress; still mixes up went / goed. (practice)"),
                ("Reading: a short story, new words", "Read page 20 aloud twice; learn 10 words",
                 "Reads well; needs help with pronunciation of -ed. (practice)"),
                ("Speaking: talking about the weekend", "Write 5 sentences about your weekend",
                 "Shy at first, then spoke a lot. (practice)"),
                ("Present perfect: have you ever ...?", "Exercises 3 and 4, page 31", "")],
    "Mandarin": [("Numbers 1-100 and telling the time", "Write the times 7:15, 9:30 and 12:45 in characters",
                  "Tones on 四 and 十 need practice. (practice)"),
                 ("Food and drinks: ordering at a restaurant", "Learn 8 new words; role play with a family member",
                  "Very motivated; loves the food topic. (practice)")],
}
PRACTICE_EXPENSES = [  # (days back, category, what for, amount, account no. or None (cash), note)
    (2, "Rent", "Room rent (practice)", 1500000, 0, "Monthly rent for the classroom"),
    (5, "Internet & phone", "Internet and phone (practice)", 350000, 0, ""),
    (8, "Teaching materials", "Workbooks and printing (practice)", 220000, None, "Paid in cash"),
    (12, "Marketing", "Instagram ad (practice)", 150000, 0, "One week, new students"),
    (16, "Transport", "Taxi to a home lesson (practice)", 45000, None, ""),
    (20, "Bank fees", "Monthly bank fee (practice)", 15000, 0, ""),
    (33, "Rent", "Room rent, last month (practice)", 1500000, 0, ""),
    (38, "Teaching materials", "Mandarin flash cards (practice)", 600, "ntd", "Bought in Taiwan"),
]
PRACTICE_HOURS = [  # (tutor no., weekday, from, until)
    (0, 0, "14:00", "20:00"), (0, 2, "14:00", "20:00"), (0, 4, "13:00", "18:00"), (0, 5, "09:00", "12:00"),
    (1, 1, "16:00", "21:00"), (1, 3, "16:00", "21:00"), (1, 6, "10:00", "14:00"),
]


PRACTICE_UNITS = (("Greetings and introductions", ""), ("Colours and shapes", ""), ("Numbers 1-20", ""),
                  ("My family", "With photos the student brings"), ("Daily routines", ""), ("Telling the time", ""))
PRACTICE_MATERIALS = (("Workbook unit 1 (PDF, practice link)", "https://example.com/practice/workbook-1.pdf", 0),
                      ("Colours song (video, practice link)", "https://example.com/practice/colours-song", 1),
                      ("Numbers worksheet (practice link)", "https://example.com/practice/numbers.pdf", 2))
# (title, details, given days ago, due in days (None: no due date), handed in, score, comment)
PRACTICE_TASKS = (("Worksheet: greetings", "Write 5 ways to say hello.", 20, -14, True, 90, "Very good, neat writing."),
                  ("Colour the picture", "Colour it and name each colour.", 12, -6, True, None, ""),
                  ("Count to 20 (video)", "Record yourself counting to 20.", 9, -2, False, None, ""),
                  ("My family poster", "Draw your family and write their names.", 2, 5, False, None, ""))


def add_practice_learning(db, today: date) -> dict:
    """0.12: a syllabus for the first practice course (units, materials, three reported lessons naming a unit), the
    second practice course's syllabus copied from it (separate afterwards), and tasks in every state: scored, handed
    in, late, to do. Once only."""
    out = {"units": 0, "materials": 0, "tasks": 0}
    courses = [r["id"] for r in db.all(                 # the courses with the most reported lessons first
        "SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.is_practice = 1 ORDER BY "
        "(SELECT COUNT(*) FROM lessons l WHERE l.student_id = s.id AND l.attendance = 'present') DESC, s.id")]
    if len(courses) < 2 or db.value(f"SELECT COUNT(*) FROM syllabus_units WHERE course_id IN "
                                    f"({','.join('?' for _ in courses)})", *courses):
        return out
    first, second = courses[0], courses[1]
    unit_ids = []
    for pos, (title, note) in enumerate(PRACTICE_UNITS, start=1):
        unit_ids.append(db.insert("syllabus_units", {"course_id": first, "position": pos, "title": title,
                                                      "note": note or None, "removed": 0}))
    for title, url, u in PRACTICE_MATERIALS:
        db.insert("materials", {"course_id": first, "title": title, "url": url, "unit_id": unit_ids[u], "note": None,
                                "removed": 0, "created_at": now_utc(), "created_by": "practice"})
    present = [r["id"] for r in db.all("SELECT id FROM lessons WHERE student_id = ? AND attendance = 'present' "
                                       "AND status != 'cancelled' ORDER BY day, start_utc", first)]
    for lid, uid in zip(present, unit_ids[:3]):          # units 1-3 done, 4-6 not yet
        db.update("lessons", lid, {"unit_id": uid})
    for pos, (title, note) in enumerate(PRACTICE_UNITS, start=1):           # the copy: a separate list
        db.insert("syllabus_units", {"course_id": second, "position": pos, "title": title, "note": note or None,
                                     "removed": 0})
    for course, picks in ((first, PRACTICE_TASKS), (second, PRACTICE_TASKS[:1] + PRACTICE_TASKS[3:])):
        for title, details, ago, due, handed, score, comment in picks:
            given = today - timedelta(days=ago)
            db.insert("tasks", {"course_id": course, "title": title, "details": details,
                                "due_date": (today + timedelta(days=due)).isoformat() if due is not None else None,
                                "unit_id": None, "url": None, "given_on": given.isoformat(), "given_by": "practice",
                                "done_at": now_utc() if handed else None,
                                "student_note": "Done (practice)" if handed else None, "work_url": None,
                                "score": score if course == first else (70 if score is not None else None),
                                "feedback": comment or None, "scored_at": now_utc() if score is not None else None,
                                "scored_by": "practice" if score is not None else None, "removed": 0})
            out["tasks"] += 1
    out["units"], out["materials"] = 2 * len(PRACTICE_UNITS), len(PRACTICE_MATERIALS)
    return out


def add_practice_extras(db, today: date) -> dict:
    """Lesson reports (topic, homework, notes; one shared), expenses and teaching hours for the practice data, each
    part once (also for practice data made before 0.10). Returns what was added."""
    out = {"reports": 0, "expenses": 0, "hours": 0, "monthly": 0}
    tutors = [r["id"] for r in db.all("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id "
                                      "WHERE u.is_practice = 1 ORDER BY t.id")]
    if not tutors:
        return out
    seen: dict[str, int] = {}
    lessons = db.all("SELECT l.id, l.attendance, st.subject FROM lessons l JOIN students st ON st.id = l.student_id "
                     "JOIN users u ON u.id = st.user_id WHERE u.is_practice = 1 AND l.attendance IS NOT NULL "
                     "AND (l.topic IS NULL OR l.topic = 'Practice lesson') ORDER BY l.start_utc")
    for les in lessons:
        if les["attendance"] != "present":
            db.update("lessons", les["id"], {"topic": None, "homework": None,
                                             "notes": "Absent: ill, the parents sent a message (practice)"})
        else:
            choices = PRACTICE_REPORTS.get(les["subject"] or "English", PRACTICE_REPORTS["English"])
            i = seen.get(les["subject"], 0)
            seen[les["subject"]] = i + 1
            topic, homework, notes = choices[i % len(choices)]
            db.update("lessons", les["id"], {"topic": topic, "homework": homework, "notes": notes or None})
        out["reports"] += 1
    if lessons:                                          # one report already shared with the student
        db.update("lessons", lessons[0]["id"], {"report_shared_at": now_utc()})
    if not db.value("SELECT COUNT(*) FROM expenses WHERE is_practice = 1"):
        from .expenses import ensure_categories
        ensure_categories(db)
        accounts = db.all("SELECT name, currency FROM payment_accounts WHERE active = 1 ORDER BY id")
        idr = [a["name"] for a in accounts if (a["currency"] or "IDR") == "IDR"]
        ntd = [a["name"] for a in accounts if a["currency"] == "NTD"]
        for back, cat, what, amount, acc, note in PRACTICE_EXPENSES:
            if acc == "ntd" and not ntd:
                continue                                 # no NTD account: this one is left out
            paid_from = ntd[0] if acc == "ntd" else (idr[acc] if acc is not None and len(idr) > acc else None)
            db.insert("expenses", {"day": (today - timedelta(days=back)).isoformat(), "category": cat, "what": what,
                                   "amount": amount, "paid_from": paid_from, "note": note or None, "removed": 0,
                                   "source": "app", "is_practice": 1, "created_at": now_utc(),
                                   "created_by": "practice"})
            out["expenses"] += 1
    # 0.11: one practice student's monthly report already shared (the others still to share)
    out["monthly"] = 0
    andi = db.value("SELECT id FROM users WHERE is_practice = 1 AND name = 'Practice Student Andi'")
    month = db.value("SELECT MAX(substr(l.day, 1, 7)) FROM lessons l JOIN students st ON st.id = l.student_id "
                     "WHERE st.user_id = ? AND l.attendance IS NOT NULL", andi) if andi else None
    if andi and month and not db.value("SELECT COUNT(*) FROM monthly_reports_shared WHERE person_id = ?", andi):
        db.insert("monthly_reports_shared", {"person_id": andi, "month": month, "shared_at": now_utc(),
                                             "shared_by": "practice"})
        out["monthly"] = 1
    if not db.value(f"SELECT COUNT(*) FROM teaching_hours WHERE tutor_id IN ({','.join('?' for _ in tutors)})",
                    *tutors):
        for t, wd, start, end in PRACTICE_HOURS:
            if t < len(tutors):
                db.insert("teaching_hours", {"tutor_id": tutors[t], "weekday": wd, "start_time": start,
                                             "end_time": end, "tz": "+7", "removed": 0})
                out["hours"] += 1
    out.update(add_practice_learning(db, today))          # 0.12
    return out


def practice_counts(db) -> dict:
    ids = "SELECT id FROM users WHERE is_practice = 1"
    return {"people": db.value(f"SELECT COUNT(*) FROM users WHERE is_practice = 1"),
            "lessons": db.value(f"SELECT COUNT(*) FROM lessons WHERE student_id IN (SELECT id FROM students WHERE "
                                f"user_id IN ({ids})) OR tutor_id IN (SELECT id FROM tutors WHERE user_id IN ({ids}))"),
            "payments": db.value(f"SELECT COUNT(*) FROM payments WHERE user_id IN ({ids})"),
            "expenses": db.value("SELECT COUNT(*) FROM expenses WHERE is_practice = 1")}


def remove_practice_data(db, user: dict) -> dict:
    """Deletes exactly the practice rows (people marked is_practice, and what belongs to them), with their proof
    files. Nothing else. A checkpoint is made by the caller first."""
    from . import storage
    ids = "SELECT id FROM users WHERE is_practice = 1"
    counts = practice_counts(db)
    files = [r["file"] for r in db.all(f"SELECT file FROM payments WHERE user_id IN ({ids}) AND file IS NOT NULL")]
    courses = f"SELECT id FROM students WHERE user_id IN ({ids})"
    tutors = f"SELECT id FROM tutors WHERE user_id IN ({ids})"
    lessons = f"SELECT id FROM lessons WHERE student_id IN ({courses}) OR tutor_id IN ({tutors})"
    db.run(f"DELETE FROM payment_lessons WHERE payment_id IN (SELECT id FROM payments WHERE user_id IN ({ids})) "
           f"OR lesson_id IN ({lessons})")
    db.run(f"DELETE FROM payments WHERE user_id IN ({ids})")
    db.run(f"DELETE FROM pay_records WHERE tutor_id IN ({tutors}) OR student_id IN ({courses})")
    db.run(f"DELETE FROM salary_payments WHERE tutor_id IN ({tutors})")
    db.run(f"DELETE FROM teaching_hours WHERE tutor_id IN ({tutors})")          # 0.10
    db.run(f"DELETE FROM reminders_sent WHERE person_id IN ({ids})")            # 0.9
    db.run(f"DELETE FROM monthly_reports_shared WHERE person_id IN ({ids})")    # 0.11
    db.run("DELETE FROM expenses WHERE is_practice = 1")                       # 0.10: only the practice ones
    for table in ("tasks", "materials", "syllabus_units"):                   # 0.12: the practice courses' learning
        db.run(f"DELETE FROM {table} WHERE course_id IN ({courses})")
    db.run(f"DELETE FROM lessons WHERE id IN ({lessons})")
    db.run(f"DELETE FROM slots WHERE student_id IN ({courses})")
    db.run(f"DELETE FROM students WHERE user_id IN ({ids})")
    db.run(f"DELETE FROM tutor_courses WHERE tutor_id IN ({tutors})")
    db.run(f"DELETE FROM tutors WHERE user_id IN ({ids})")
    db.run("DELETE FROM users WHERE is_practice = 1")
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "practice",
                             "action": "practice_removed", "after": str(counts)})
    db.commit()
    for name in files:                                   # only the proof files of the practice payments
        try:
            os.remove(storage.path(name))
        except (OSError, ValueError):
            pass
    return counts
