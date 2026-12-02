"""How a student course is written in the lesson records (owner, 29 Nov 2026: "the full name, because more than one
person can have the same nickname"): the full name; "Full name (nickname)" only when the same full name has courses
with the same teacher under DIFFERENT nicknames (e.g. a Private and a Group course, "Ayu" / "Ayu G"), so every lesson
row still points at one course; without a full name, the nickname. Two Setup rows that repeat each other (same full
name, teacher AND nickname) are one course and get no bracket (owner, 2 Dec 2026: "there shouldn't be '(nickname)'").
The one rule for the app (tutors' pay, Finance, CAPY LESSON REPORTS) and the Excel (lesson rows, RECORDS, the slip,
the dropdowns; the same rule as a formula in excel_export)."""


def text_key(text) -> str:
    """A name as compared: spaces tidied, capitals ignored."""
    return " ".join(str(text or "").split()).casefold()


def nickname_of(course: dict) -> str:
    return (course.get("nickname") or "").strip() or (course.get("person_name") or course.get("name") or "").strip()


def written_names(courses: list[dict]) -> dict[int, str]:
    """courses: id, tutor_id, nickname / person_name, full_name -> {course id: how it is written}."""
    nicks: dict[tuple, set] = {}
    for c in courses:
        full = (c.get("full_name") or "").strip()
        if full:
            nicks.setdefault((text_key(full), c.get("tutor_id")), set()).add(text_key(nickname_of(c)))
    out = {}
    for c in courses:
        full, nick = (c.get("full_name") or "").strip(), nickname_of(c)
        if not full:
            out[c["id"]] = nick
        elif len(nicks[(text_key(full), c.get("tutor_id"))]) > 1 and nick:
            out[c["id"]] = f"{full} ({nick})"
        else:
            out[c["id"]] = full
    return out


def name_keys(courses: list[dict], aliases=()) -> dict[tuple, int]:
    """(tutor, text_key(name)) -> course id, for every way a lesson row may name a course of that tutor: its written
    name first; then the older forms: the nickname, the person's name, the full name, "Full name (nickname)", and
    the names it had before a correction (aliases: (tutor, old name, course id), 0.17). A name that could mean two
    courses of the same tutor is never guessed (left out), unless it is one course's own written name.
    `tutor` is whatever the courses carry in "tutor_id" (an id, or a tutor's name key)."""
    written = written_names(courses)
    out: dict[tuple, int] = {}
    for c in courses:
        out[(c.get("tutor_id"), text_key(written[c["id"]]))] = c["id"]
    seen: dict[tuple, set] = {}
    for c in courses:
        full, nick = (c.get("full_name") or "").strip(), nickname_of(c)
        texts = {nick, c.get("person_name") or c.get("name"), full}
        if full and nick:
            texts.add(f"{full} ({nick})")
        for t in texts:
            if t:
                seen.setdefault((c.get("tutor_id"), text_key(t)), set()).add(c["id"])
    for tutor, old, cid in aliases:
        if old:
            seen.setdefault((tutor, text_key(old)), set()).add(cid)
    # rows that repeat each other (same tutor, nickname and full name, e.g. two Setup rows) are one course, no guess
    same = {c["id"]: (c.get("tutor_id"), text_key(nickname_of(c)), text_key(c.get("full_name"))) for c in courses}
    for k, ids in seen.items():
        if k not in out and len({same.get(i, i) for i in ids}) == 1:
            out[k] = min(ids)
    return out


def all_written(db) -> dict[int, str]:
    """{course id: how it is written} for every course in the app."""
    return written_names(db.all("SELECT s.id, s.tutor_id, s.nickname, u.name AS person_name, u.full_name "
                                "FROM students s JOIN users u ON u.id = s.user_id"))


def aliases(db) -> list[tuple]:
    """(tutor id, old written name, course id): the names courses had before a correction (0.17, table
    name_aliases), so lesson rows still written with the old name find their course and are renamed."""
    return [(r["tutor_id"], r["old_name"], r["course_id"])
            for r in db.all("SELECT tutor_id, old_name, course_id FROM name_aliases ORDER BY id")]
