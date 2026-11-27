"""Learning (milestone 10, N7; owner, 28 Nov 2026): per student course
- a syllabus: the course's own list of units, in order (each student their own list; a list can be copied from another
  student's course to save typing, and is separate afterwards);
- materials: links only (Google Drive, YouTube, websites), nothing stored in the app;
- tasks: given by the tutor (title, what to do, due date, unit, link), handed in by the student (done, a note, a link to
  their work), scored 0-100 by the tutor with a comment.
A unit is done once a lesson report names it (lessons.unit_id, reported Present): the only way, no second tick box.
In Excel: CAPY LESSON REPORTS (a Unit column, SYLLABUS PROGRESS, TASKS AND SCORES)."""
import json
from datetime import date

from .db import now_utc


def course_row(db, course_id: int) -> dict | None:
    return db.one("SELECT s.*, u.name AS student_name, u.id AS person_id, u.is_practice, tu.name AS tutor_name "
                  "FROM students s JOIN users u ON u.id = s.user_id LEFT JOIN tutors t ON t.id = s.tutor_id "
                  "LEFT JOIN users tu ON tu.id = t.user_id WHERE s.id = ?", course_id)


def access(db, user: dict, course_id: int) -> str | None:
    """'edit' (the admin tutor, the course's tutor), 'view' (the student of it) or None."""
    if not user:
        return None
    c = db.one("SELECT user_id, tutor_id FROM students WHERE id = ?", course_id)
    if not c:
        return None
    if user["role"] == "admin":
        return "edit"
    if user["role"] == "tutor":
        tid = db.value("SELECT id FROM tutors WHERE user_id = ?", user["id"])
        return "edit" if tid and c["tutor_id"] == tid else None
    return "view" if c["user_id"] == user["id"] else None


def subject_of(db, course: dict) -> str:
    """The course's subject by the CapyCourse rule (its own, else its tutor's), like the rest of the app."""
    if course.get("subject"):
        return course["subject"]
    return db.value("SELECT subject FROM tutor_courses WHERE tutor_id = ? ORDER BY id LIMIT 1", course.get("tutor_id")) or ""


def units(db, course_id: int) -> list[dict]:
    """The course's units in order, each with the days it was taught (lessons reported Present naming it) and done."""
    rows = db.all("SELECT * FROM syllabus_units WHERE course_id = ? AND COALESCE(removed, 0) = 0 "
                  "ORDER BY position, id", course_id)
    taught: dict[int, list] = {}
    for les in db.all("SELECT unit_id, day FROM lessons WHERE student_id = ? AND unit_id IS NOT NULL "
                      "AND attendance = 'present' AND status != 'cancelled' ORDER BY day", course_id):
        taught.setdefault(les["unit_id"], []).append(les["day"])
    for i, u in enumerate(rows, start=1):
        u["number"] = i
        u["days"] = taught.get(u["id"], [])
        u["done"] = bool(u["days"])
    return rows


def progress(db, course_id: int) -> dict:
    us = units(db, course_id)
    done = sum(1 for u in us if u["done"])
    return {"done": done, "total": len(us), "percent": round(done * 100 / len(us)) if us else 0}


def materials(db, course_id: int) -> list[dict]:
    return db.all("SELECT m.*, su.title AS unit_title FROM materials m LEFT JOIN syllabus_units su ON su.id = m.unit_id "
                  "WHERE m.course_id = ? AND COALESCE(m.removed, 0) = 0 ORDER BY su.position, m.id", course_id)


def task_state(t: dict, today: date) -> str:
    if t["score"] is not None:
        return "scored"
    if t["done_at"]:
        return "handed_in"
    if t["due_date"] and t["due_date"] < today.isoformat():
        return "late"
    return "to_do"


def tasks(db, course_id: int, today: date) -> list[dict]:
    rows = db.all("SELECT k.*, su.title AS unit_title FROM tasks k LEFT JOIN syllabus_units su ON su.id = k.unit_id "
                  "WHERE k.course_id = ? AND COALESCE(k.removed, 0) = 0 ORDER BY COALESCE(k.due_date, k.given_on) DESC, "
                  "k.id DESC", course_id)
    for t in rows:
        t["state"] = task_state(t, today)
    return rows


def average(rows: list[dict]) -> float | None:
    scores = [t["score"] for t in rows if t.get("score") is not None]
    if not scores:
        return None
    avg = round(sum(scores) / len(scores), 1)
    return int(avg) if avg == int(avg) else avg              # 90, not 90.0


def copy_choices(db, user: dict, course_id: int) -> list[dict]:
    """Other courses with a syllabus that this user may copy from (the admin tutor: all; a tutor: their own)."""
    tid = db.value("SELECT id FROM tutors WHERE user_id = ?", user["id"]) if user["role"] == "tutor" else None
    mine = " AND s.tutor_id = ?" if tid else ""
    return db.all("SELECT s.id, u.name AS student_name, s.subject, s.class_type, "
                  "(SELECT COUNT(*) FROM syllabus_units su WHERE su.course_id = s.id AND COALESCE(su.removed, 0) = 0) AS n "
                  "FROM students s JOIN users u ON u.id = s.user_id "
                  f"WHERE s.id != ?{mine} AND EXISTS (SELECT 1 FROM syllabus_units su WHERE su.course_id = s.id "
                  "AND COALESCE(su.removed, 0) = 0) ORDER BY u.name", course_id, *([tid] if tid else []))


def copy_from(db, user: dict, source_id: int, course_id: int) -> int:
    """Copy the source course's units and materials to the end of this course's lists (separate afterwards). Logged
    with the new ids, so Undo removes exactly them. Returns the change_log id."""
    start = (db.value("SELECT MAX(position) FROM syllabus_units WHERE course_id = ?", course_id) or 0)
    new_units, new_materials, mapping = [], [], {}
    for i, u in enumerate(units(db, source_id), start=1):
        nid = db.insert("syllabus_units", {"course_id": course_id, "position": start + i, "title": u["title"],
                                           "note": u["note"], "removed": 0})
        mapping[u["id"]] = nid
        new_units.append(nid)
    for m in materials(db, source_id):
        new_materials.append(db.insert("materials", {"course_id": course_id, "title": m["title"], "url": m["url"],
                                                     "unit_id": mapping.get(m["unit_id"]), "note": m["note"],
                                                     "removed": 0, "created_at": now_utc(),
                                                     "created_by": user["name"]}))
    log_id = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"],
                                      "entity": "learning_copy", "row_id": course_id, "action": "copied",
                                      "after": json.dumps({"units": new_units, "materials": new_materials,
                                                           "from": source_id})})
    db.commit()
    return log_id


def undo_copy(db, after: str):
    ids = json.loads(after or "{}")
    for uid in ids.get("units", []):
        db.run("DELETE FROM syllabus_units WHERE id = ?", uid)
    for mid in ids.get("materials", []):
        db.run("DELETE FROM materials WHERE id = ?", mid)


def move(db, unit_id: int, way: str) -> int | None:
    """Move a unit one place up or down in its course's list. Returns the course id."""
    u = db.one("SELECT * FROM syllabus_units WHERE id = ? AND COALESCE(removed, 0) = 0", unit_id)
    if not u:
        return None
    rows = units(db, u["course_id"])
    ids = [x["id"] for x in rows]
    i = ids.index(unit_id)
    j = i - 1 if way == "up" else i + 1
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
    for pos, uid in enumerate(ids, start=1):
        db.update("syllabus_units", uid, {"position": pos})
    db.commit()
    return u["course_id"]


def to_score(db, tutor_id: int | None = None) -> int:
    """Tasks handed in, not scored yet (a tutor: their own courses)."""
    mine = " AND s.tutor_id = ?" if tutor_id else ""
    return db.value("SELECT COUNT(*) FROM tasks k JOIN students s ON s.id = k.course_id WHERE COALESCE(k.removed, 0) = 0 "
                    f"AND k.done_at IS NOT NULL AND k.score IS NULL{mine}", *([tutor_id] if tutor_id else [])) or 0


def to_do(db, person_id: int) -> int:
    """A student's tasks not handed in yet (also late ones)."""
    return db.value("SELECT COUNT(*) FROM tasks k JOIN students s ON s.id = k.course_id WHERE s.user_id = ? "
                    "AND COALESCE(k.removed, 0) = 0 AND k.done_at IS NULL", person_id) or 0


def month_learning(db, person_id: int, month: str, lessons: list[dict], tutor_id: int | None = None) -> dict:
    """For the monthly report: the units covered in the month (from its reported lessons) with each course's
    progress, and the tasks given that month with their scores and the average."""
    covered = []
    seen = set()
    for les in lessons:
        if les.get("unit_id") and les["attendance"] == "present" and les["unit_id"] not in seen:
            seen.add(les["unit_id"])
            u = db.one("SELECT su.title, su.course_id FROM syllabus_units su WHERE su.id = ?", les["unit_id"])
            if u:
                covered.append({"title": u["title"], "course_id": u["course_id"], "day": les["day"]})
    mine = " AND s.tutor_id = ?" if tutor_id else ""
    courses = db.all(f"SELECT s.id, s.subject, s.tutor_id FROM students s WHERE s.user_id = ?{mine}",
                     person_id, *([tutor_id] if tutor_id else []))
    prog = [{"course_id": c["id"], "subject": subject_of(db, c), **progress(db, c["id"])} for c in courses]
    ks = db.all("SELECT k.*, s.subject, s.tutor_id FROM tasks k JOIN students s ON s.id = k.course_id "
                f"WHERE s.user_id = ? AND COALESCE(k.removed, 0) = 0 AND k.given_on LIKE ?{mine} ORDER BY k.given_on",
                person_id, month + "%", *([tutor_id] if tutor_id else []))
    for k in ks:
        k["subject_used"] = subject_of(db, k)
    return {"covered": covered, "progress": [p for p in prog if p["total"]], "tasks": ks, "average": average(ks)}
