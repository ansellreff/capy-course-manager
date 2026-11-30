"""How a student course is written in the lesson records (owner, 29 Nov 2026: "the full name, because more than one
person can have the same nickname"): the full name; when the same full name has more than one course with the same
teacher (e.g. a Private and a Group course), "Full name (nickname)", so every lesson row still points at one course;
without a full name, the nickname. The one rule for the app (tutors' pay, Finance, CAPY LESSON REPORTS) and the
Excel (lesson rows, RECORDS, the slip, the dropdowns; the same rule as a formula in excel_export)."""


def nickname_of(course: dict) -> str:
    return (course.get("nickname") or "").strip() or (course.get("person_name") or course.get("name") or "").strip()


def written_names(courses: list[dict]) -> dict[int, str]:
    """courses: id, tutor_id, nickname / person_name, full_name -> {course id: how it is written}."""
    count: dict[tuple, int] = {}
    for c in courses:
        full = (c.get("full_name") or "").strip()
        if full:
            k = (" ".join(full.casefold().split()), c.get("tutor_id"))
            count[k] = count.get(k, 0) + 1
    out = {}
    for c in courses:
        full, nick = (c.get("full_name") or "").strip(), nickname_of(c)
        if not full:
            out[c["id"]] = nick
        elif count[(" ".join(full.casefold().split()), c.get("tutor_id"))] > 1 and nick:
            out[c["id"]] = f"{full} ({nick})"
        else:
            out[c["id"]] = full
    return out


def all_written(db) -> dict[int, str]:
    """{course id: how it is written} for every course in the app."""
    return written_names(db.all("SELECT s.id, s.tutor_id, s.nickname, u.name AS person_name, u.full_name "
                                "FROM students s JOIN users u ON u.id = s.user_id"))
