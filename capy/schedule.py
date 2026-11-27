"""The schedule: weekly times per student (slots) -> lessons, 4 weeks ahead (docs/archive/SCHEDULE_STUDY.md).

A lesson is stored once, with its start in UTC; everybody sees it in their own time zone (GMT+7 / GMT+8).
A lesson made from a weekly time remembers that time (slot_id) and its original day (slot_day), so moving it to
another day never makes the original one again."""
from datetime import date, datetime, time, timedelta, timezone

from .db import now_utc

AHEAD_DAYS = 28                 # Q3a: 4 weeks
BEHIND_DAYS = 7
DURATIONS = (30, 45, 60, 90, 120)
# A lesson nobody touched yet (it may be remade when the weekly time changes)
UNTOUCHED = ("status = 'scheduled' AND attendance IS NULL AND reply IS NULL AND reported_at IS NULL "
             "AND topic IS NULL AND price IS NULL AND note IS NULL AND edited IS NULL")   # edited: moved / substitute


def zone(tz: str) -> timezone:
    return timezone(timedelta(hours=8 if tz == "+8" else 7))


def to_utc(day: str, hhmm: str, tz: str) -> str:
    h, m = (int(x) for x in hhmm.split(":"))
    local = datetime.combine(date.fromisoformat(day), time(h, m), tzinfo=zone(tz))
    return local.astimezone(timezone.utc).replace(tzinfo=None).isoformat(timespec="minutes")


def local(start_utc: str, tz: str) -> datetime:
    return datetime.fromisoformat(start_utc).replace(tzinfo=timezone.utc).astimezone(zone(tz))


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="minutes")


def today_in(tz: str) -> date:
    return datetime.now(zone(tz)).date()


def parse_time(text: str) -> str:
    """'16:00', '16.00', '4:30' -> 'HH:MM'. Raises ValueError."""
    s = (text or "").strip().replace(".", ":")
    h, m = s.split(":") if ":" in s else (s, "0")
    h, m = int(h), int(m)
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(text)
    return f"{h:02d}:{m:02d}"


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())            # Monday


# ---------------------------------------------------------------- making lessons from the weekly times

def make_lessons(db, first: date, last: date, slot_id: int | None = None) -> int:
    """Add the missing lessons of every active weekly time (or one) between two days. Returns how many."""
    where, args = "s.active = 1 AND st.status = 'active'", []
    if slot_id is not None:
        where += " AND s.id = ?"
        args.append(slot_id)
    slots = db.all("SELECT s.*, st.tutor_id FROM slots s JOIN students st ON st.id = s.student_id "
                   f"WHERE {where}", *args)
    if not slots:
        return 0
    have = {(r["slot_id"], r["slot_day"]) for r in db.all(
        "SELECT slot_id, slot_day FROM lessons WHERE slot_id IS NOT NULL AND slot_day >= ? AND slot_day <= ?",
        first.isoformat(), last.isoformat())}
    added = 0
    for s in slots:
        d = first + timedelta(days=(s["weekday"] - first.weekday()) % 7)
        while d <= last:
            day = d.isoformat()
            # empty first day = from the day the weekly time was made (never lessons in the past before it)
            if (s["valid_from"] or s["created_on"] or "") <= day and (not s["valid_until"] or day <= s["valid_until"]) \
                    and (s["id"], day) not in have:
                db.insert("lessons", {"student_id": s["student_id"], "tutor_id": s["tutor_id"], "slot_id": s["id"],
                                      "slot_day": day, "day": day, "start_time": s["start_time"],
                                      "start_utc": to_utc(day, s["start_time"], s["tz"]), "minutes": s["minutes"],
                                      "tz": s["tz"]})
                added += 1
            d += timedelta(days=7)
    return added


def keep_ahead(db, tz: str = "+7"):
    """Called by the schedule pages: lessons exist from a week ago to 4 weeks ahead (only the missing part is made)."""
    today = today_in(tz)
    last = today + timedelta(days=AHEAD_DAYS)
    done = db.setting("lessons_made_until")
    first = today - timedelta(days=BEHIND_DAYS)
    if done and date.fromisoformat(done) >= last:
        return
    if done:
        first = max(first, date.fromisoformat(done) + timedelta(days=1))
    make_lessons(db, first, last)
    db.set_setting("lessons_made_until", last.isoformat())
    db.commit()


def refresh_slot(db, slot_id: int, tz: str = "+7"):
    """After a weekly time changed: its coming, untouched lessons are made again (touched ones stay as they are)."""
    db.run(f"DELETE FROM lessons WHERE slot_id = ? AND start_utc > ? AND {UNTOUCHED}", slot_id, utc_now())
    today = today_in(tz)
    make_lessons(db, today, today + timedelta(days=AHEAD_DAYS), slot_id)


def refresh_student(db, student_id: int, tz: str = "+7"):
    """After a student changed (tutor, status): coming untouched lessons follow (on break / stopped: removed)."""
    st = db.one("SELECT tutor_id, status FROM students WHERE id = ?", student_id)
    if not st:
        return
    if st["status"] != "active":
        db.run(f"DELETE FROM lessons WHERE student_id = ? AND slot_id IS NOT NULL AND start_utc > ? AND {UNTOUCHED}",
               student_id, utc_now())
        return
    db.run(f"UPDATE lessons SET tutor_id = ? WHERE student_id = ? AND start_utc > ? AND {UNTOUCHED}",
           st["tutor_id"], student_id, utc_now())
    for s in db.all("SELECT id FROM slots WHERE student_id = ?", student_id):
        refresh_slot(db, s["id"], tz)


# ---------------------------------------------------------------- reading lessons

# l.student_id = the course; l.tutor_id = who teaches this lesson (a substitute when it differs from the course's)
LESSON_SELECT = ("SELECT l.*, u.name AS student_name, tu.name AS tutor_name, st.class_type, st.subject, su.title AS unit_title, "
                 "st.user_id AS student_user, st.tutor_id AS course_tutor_id, cu.name AS course_tutor_name "
                 "FROM lessons l JOIN students st ON st.id = l.student_id "
                 "JOIN users u ON u.id = st.user_id LEFT JOIN tutors t ON t.id = l.tutor_id "
                 "LEFT JOIN users tu ON tu.id = t.user_id LEFT JOIN tutors ct ON ct.id = st.tutor_id "
                 "LEFT JOIN users cu ON cu.id = ct.user_id "
                 "LEFT JOIN syllabus_units su ON su.id = l.unit_id")       # 0.12: the unit taught


def lessons(db, where: str = "1 = 1", *args, order: str = "l.start_utc") -> list[dict]:
    return db.all(f"{LESSON_SELECT} WHERE {where} ORDER BY {order}", *args)


def state(lesson: dict, noshow_cutoff: str | None = None) -> str:
    """One word for the lesson's badge. noshow_cutoff: lessons starting before it and still not paid are
    'No show · not paid' (capy/payments.py; None = that rule is off)."""
    if lesson["status"] == "cancelled":
        return "cancelled"
    if lesson["attendance"]:
        return lesson["attendance"]                        # present / absent / excused
    if noshow_cutoff and lesson.get("pay_status") != "paid" and lesson["start_utc"] <= noshow_cutoff:
        return "noshow_unpaid"
    if lesson["start_utc"] < utc_now():
        return "to_report"
    if lesson["reply"] == "declined":
        return "declined"
    if lesson["reply"] == "confirmed":
        return "confirmed"
    return "scheduled"


def counts(lesson: dict) -> int:
    """Sessions that count for the bill and the tutor's pay (Q1a: only Present; blank sessions = 1, like Excel)."""
    if lesson["status"] == "cancelled" or lesson["attendance"] != "present":
        return 0
    return lesson["sessions"] or 1


def reply(db, lesson_id: int, answer: str):
    db.update("lessons", lesson_id, {"reply": answer, "reply_at": now_utc()})
    db.commit()
