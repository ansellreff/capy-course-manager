"""The monthly student report (milestone 9, N3; owner, 27 Nov 2026): one student's month on one A4 page, in English
or Indonesian: their courses, attendance (present / absent / excused, sessions), every reported lesson (date,
subject, tutor, attendance, topic, homework; the tutor's notes stay inside, like the shared lesson report) and the
month's payments with the Finance words and rules (revenue, paid, outstanding: money_overview.per_student). Shared by
WhatsApp, marked "shared on" (table monthly_reports_shared, Undo). In Excel: CAPY LESSON REPORTS, part "per student
per month". A tutor sees only the lessons they taught, without payments."""
from . import schedule
from .db import now_utc


def reported(db, rules, person_id: int, month: str, tutor_id: int | None = None) -> list[dict]:
    """The student's lessons of the month that were reported (present, absent or excused), oldest first. tutor_id:
    only the lessons that tutor taught (a tutor's view)."""
    mine = " AND l.tutor_id = ?" if tutor_id else ""
    rows = schedule.lessons(db, "l.student_id IN (SELECT id FROM students WHERE user_id = ?) AND l.day LIKE ? "
                                f"AND l.attendance IS NOT NULL AND l.status != 'cancelled'{mine}",
                            person_id, month + "%", *([tutor_id] if tutor_id else []))
    for les in rows:
        les["subject_used"] = rules.lesson(les)["subject"] or les.get("subject") or ""
    return rows


def counts(lessons: list[dict]) -> dict:
    out = {"lessons": len(lessons), "present": 0, "absent": 0, "excused": 0, "sessions": 0}
    for les in lessons:
        out[les["attendance"]] = out.get(les["attendance"], 0) + 1
        if les["attendance"] == "present":
            out["sessions"] += les["sessions"] or 1
    return out


def last_shared(db, person_id: int, month: str) -> dict | None:
    return db.one("SELECT * FROM monthly_reports_shared WHERE person_id = ? AND month = ? ORDER BY id DESC LIMIT 1",
                  person_id, month)


def report(db, rules, person_id: int, month: str, tutor_id: int | None = None) -> dict | None:
    """Everything the report page shows. None: no such student."""
    from .money_overview import per_student
    person = db.one("SELECT * FROM users WHERE id = ? AND role = 'student'", person_id)
    if not person:
        return None
    mine = " AND s.tutor_id = ?" if tutor_id else ""
    courses = db.all("SELECT s.*, tu.name AS tutor_name FROM students s LEFT JOIN tutors t ON t.id = s.tutor_id "
                     f"LEFT JOIN users tu ON tu.id = t.user_id WHERE s.user_id = ?{mine} ORDER BY s.id",
                     person_id, *([tutor_id] if tutor_id else []))
    lessons = reported(db, rules, person_id, month, tutor_id)
    money = None
    if tutor_id is None:                                   # payments: the admin tutor and the student only
        money = next((s for s in per_student(db, rules, month) if s["person_id"] == person_id),
                     {"billed": 0, "paid": 0, "owed": 0, "lessons": 0, "sessions": 0})
    from .learning import month_learning                   # 0.12: units covered, tasks and scores
    return {"person": person, "month": month, "courses": courses, "lessons": lessons, "counts": counts(lessons),
            "money": money, "shared": last_shared(db, person_id, month),
            "learning": month_learning(db, person_id, month, lessons, tutor_id)}


def month_list(db, rules, month: str, tutor_id: int | None = None) -> list[dict]:
    """Every student with reported lessons in the month (a tutor: their own students), with the counts and when the
    report was shared; the Students → Monthly reports tab."""
    mine = " AND l.tutor_id = ?" if tutor_id else ""
    people = db.all("SELECT DISTINCT st.user_id AS id, u.name, u.is_practice FROM lessons l "
                    "JOIN students st ON st.id = l.student_id JOIN users u ON u.id = st.user_id "
                    f"WHERE l.day LIKE ? AND l.attendance IS NOT NULL AND l.status != 'cancelled'{mine} "
                    "ORDER BY u.name", month + "%", *([tutor_id] if tutor_id else []))
    for p in people:
        p["counts"] = counts(reported(db, rules, p["id"], month, tutor_id))
        p["shared"] = last_shared(db, p["id"], month)
    return people


def months_of(db, person_id: int) -> list[str]:
    """The months the student has reported lessons in, newest first (the student's own list)."""
    return [r["m"] for r in db.all(
        "SELECT DISTINCT substr(l.day, 1, 7) AS m FROM lessons l JOIN students st ON st.id = l.student_id "
        "WHERE st.user_id = ? AND l.attendance IS NOT NULL AND l.status != 'cancelled' ORDER BY m DESC", person_id)]


def message(rep: dict, lang: str, month_label: str, link: str | None) -> str:
    """The WhatsApp message in the student's language: the month's attendance and where to open the report."""
    from .i18n import t_in
    c = rep["counts"]
    text = t_in(lang, "mreport.message", name=rep["person"]["name"], month=month_label, present=c["present"],
                absent=c["absent"], excused=c["excused"], sessions=c["sessions"])
    return text + "\n" + (t_in(lang, "mreport.message_link", link=link) if link else t_in(lang, "mreport.message_app"))


def mark_shared(db, user: dict, person_id: int, month: str) -> int:
    """'Shared on …' for that month (logged, so the message offers Undo). Returns the change_log id."""
    sid = db.insert("monthly_reports_shared", {"person_id": person_id, "month": month, "shared_at": now_utc(),
                                               "shared_by": user["name"]})
    log_id = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"],
                                      "entity": "monthly_report", "row_id": sid, "action": "shared",
                                      "after": month})
    db.commit()
    return log_id
