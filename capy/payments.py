"""Pay before the lesson (owner, 26 Nov 2026). Capy Course is paid per lesson, in advance; a student may take a single
lesson. A lesson's payment: not paid -> proof sent (pending) -> paid (by a confirmed proof, or by hand) ; a rejected
proof sets its lessons back to not paid, with the reason for the student. Still not paid at the "no show" moment
(Settings: at the lesson's start or N hours before, or off) -> the lesson shows "No show · not paid" to the student
and the tutor, and counts 0. The admin tutor can always mark a lesson paid or not paid by hand."""
from datetime import datetime, timedelta, timezone

from .db import now_utc
from . import schedule

NOSHOW_CHOICES = (-1, 0, 1, 2, 3, 6, 12, 24)        # hours before the start; -1 = off, 0 = at the start


def noshow_cutoff(db) -> str | None:
    """Lessons starting before this moment (UTC) and still not paid are 'No show · not paid'. None = switched off."""
    hours = int(db.setting("noshow_hours", 0) or 0)
    if hours < 0:
        return None
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).replace(tzinfo=None).isoformat(timespec="minutes")


def pay_state(lesson: dict) -> str:
    return {"paid": "paid", "pending": "pending"}.get(lesson.get("pay_status") or "", "unpaid")


def sessions_of(lesson: dict) -> int:
    """Sessions to pay for: the reported number, else 2 for a lesson of 2 hours or more (as Excel), else 1."""
    return lesson.get("sessions") or (2 if (lesson.get("minutes") or 0) >= 120 else 1)


def amounts(db, lessons: list[dict], idr_per_ntd: float) -> list[dict]:
    """Adds 'amount' and 'currency' to each lesson: price per session (CapyCourse rules, the lesson's own price
    first) x sessions. A course paid in NT$ with its own price stays in NT$."""
    from .money import DEFAULT_ADMIN_FEE, terms
    from .views import rate_table, tutor_courses
    rates, courses_of = rate_table(db), tutor_courses(db)
    default_admin = int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE))
    cache = {}
    for les in lessons:
        course = cache.get(les["student_id"]) or db.one("SELECT * FROM students WHERE id = ?", les["student_id"])
        cache[les["student_id"]] = course
        n = sessions_of(les)
        own = les.get("price") if les.get("price") is not None else course["price"]
        if course["price_currency"] == "NTD" and own is not None:
            les["amount"], les["currency"] = own * n, "NTD"
        else:
            tm = terms(course, None, courses_of.get(course["tutor_id"], []), rates, default_admin, idr_per_ntd,
                       les.get("price"))
            les["amount"], les["currency"] = (None if tm["price"] is None else tm["price"] * n), "IDR"
    return lessons


def total(lessons: list[dict], idr_per_ntd: float) -> tuple[int | None, str]:
    """One amount for several lessons: in NT$ when all are NT$, else in rupiah."""
    if any(x["amount"] is None for x in lessons):
        return None, "IDR"
    if lessons and all(x["currency"] == "NTD" for x in lessons):
        return sum(x["amount"] for x in lessons), "NTD"
    return round(sum(x["amount"] * (idr_per_ntd if x["currency"] == "NTD" else 1) for x in lessons)), "IDR"


def payable(db, user_id: int, tz: str) -> list[dict]:
    """The person's lessons that can be paid here: coming ones (not started, not cancelled) and, since 0.9, lessons
    that took place (Present) and are still owed; never paid ones or ones with a proof waiting. Owed ones first."""
    return schedule.lessons(db, "st.user_id = ? AND l.pay_status IS NULL AND l.status != 'cancelled' AND "
                                "((l.status = 'scheduled' AND l.start_utc > ? AND l.attendance IS NULL) "
                                "OR l.attendance = 'present')", user_id, schedule.utc_now(),
                            order="(l.attendance IS NULL), l.start_utc")


def _log(db, user, entity_id, action, after=None) -> int:
    return db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "payment",
                                    "row_id": entity_id, "action": action, "after": after})


def submit(db, user: dict, lesson_ids: list[int], file_name: str, file_type: str, note: str,
           idr_per_ntd: float, tz: str) -> int:
    """A student sends a proof for some of their payable lessons. Returns the payment id. Raises ValueError."""
    allowed = {x["id"]: x for x in payable(db, user["id"], tz)}
    chosen = [allowed[i] for i in lesson_ids if i in allowed]
    if not chosen or len(chosen) != len(set(lesson_ids)):
        raise ValueError("lessons")
    amount, currency = total(amounts(db, chosen, idr_per_ntd), idr_per_ntd)
    pid = db.insert("payments", {"user_id": user["id"], "amount": amount, "currency": currency, "file": file_name,
                                 "file_type": file_type, "note": (note or "")[:500] or None, "sent_at": now_utc(),
                                 "status": "pending"})
    for les in chosen:
        db.insert("payment_lessons", {"payment_id": pid, "lesson_id": les["id"]})
        db.update("lessons", les["id"], {"pay_status": "pending", "payment_id": pid})
    _log(db, user, pid, "proof_sent", str(len(chosen)))
    db.commit()
    return pid


def lessons_of(db, payment_id: int) -> list[dict]:
    return schedule.lessons(db, "l.id IN (SELECT lesson_id FROM payment_lessons WHERE payment_id = ?)", payment_id)


def confirm(db, admin: dict, payment_id: int, paid_into: str | None):
    p = db.one("SELECT * FROM payments WHERE id = ?", payment_id)
    if not p or p["status"] != "pending":
        raise ValueError("state")
    db.update("payments", payment_id, {"status": "confirmed", "checked_by": admin["name"], "checked_at": now_utc(),
                                       "paid_into": paid_into or None, "reason": None})
    day = schedule.today_in(admin.get("tz") or "+7").isoformat()
    for les in lessons_of(db, payment_id):
        if les["payment_id"] == payment_id:
            db.update("lessons", les["id"], {"pay_status": "paid", "paid_how": "proof", "paid_at": day,
                                             "paid_into": paid_into or None})
    log_id = _log(db, admin, payment_id, "proof_confirmed")
    db.commit()
    return log_id


def reject(db, admin: dict, payment_id: int, reason: str):
    p = db.one("SELECT * FROM payments WHERE id = ?", payment_id)
    if not p or p["status"] != "pending":
        raise ValueError("state")
    db.update("payments", payment_id, {"status": "rejected", "checked_by": admin["name"], "checked_at": now_utc(),
                                       "reason": (reason or "")[:300] or None})
    for les in lessons_of(db, payment_id):
        if les["payment_id"] == payment_id:
            db.update("lessons", les["id"], {"pay_status": None, "payment_id": None, "paid_how": None,
                                             "paid_at": None, "paid_into": None})
    log_id = _log(db, admin, payment_id, "proof_rejected")
    db.commit()
    return log_id


def reopen(db, admin: dict, payment_id: int):
    """Undo a confirm or a reject: the proof is waiting again, its lessons are 'proof sent' again."""
    p = db.one("SELECT * FROM payments WHERE id = ?", payment_id)
    if not p or p["status"] == "pending":
        raise ValueError("state")
    db.update("payments", payment_id, {"status": "pending", "checked_by": None, "checked_at": None, "reason": None})
    for les in lessons_of(db, payment_id):
        if les["payment_id"] in (payment_id, None) and les["pay_status"] in ("paid", None) \
                and les["paid_how"] in ("proof", None):
            db.update("lessons", les["id"], {"pay_status": "pending", "payment_id": payment_id, "paid_how": None,
                                             "paid_at": None, "paid_into": None})
    log_id = _log(db, admin, payment_id, "proof_reopened")
    db.commit()
    return log_id
