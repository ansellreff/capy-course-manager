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
                                  "parent_name": f"Practice Parent of {short}", "level": "SMA 1",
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
        name, kind = proof_file([f"PRACTICE / LATIHAN · Transfer receipt", f"From: Practice Parent of {short}",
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


def practice_counts(db) -> dict:
    ids = "SELECT id FROM users WHERE is_practice = 1"
    return {"people": db.value(f"SELECT COUNT(*) FROM users WHERE is_practice = 1"),
            "lessons": db.value(f"SELECT COUNT(*) FROM lessons WHERE student_id IN (SELECT id FROM students WHERE "
                                f"user_id IN ({ids})) OR tutor_id IN (SELECT id FROM tutors WHERE user_id IN ({ids}))"),
            "payments": db.value(f"SELECT COUNT(*) FROM payments WHERE user_id IN ({ids})")}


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
