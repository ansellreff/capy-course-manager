"""Milestone 10 (version 0.12): Learning per student course: the syllabus (each student their own list, copy from
another student, progress from the lesson reports), materials (links only) and tasks (hand in, score 0-100); who
may do what; the monthly report's part; the Excel parts in CAPY LESSON REPORTS. MADE-UP data only."""
import re

from capy.db import get_db
from conftest import post
from test_app import add, add_student, add_tutor, sign_in_with_code
from test_tutor_pay import a_lesson, today


def a_unit(admin, cid, title):
    r = save_in(admin, "unit", cid, {"title": title, "note": ""})
    assert r.status_code == 302 and f"/courses/{cid}/learning" in r.headers["Location"], r.data[:400]
    with admin.application.app_context():
        return get_db().value("SELECT id FROM syllabus_units WHERE course_id = ? ORDER BY id DESC LIMIT 1", cid)


def save_in(admin, entity, cid, values, row_id=None):
    """Preview then save one learning record (a new one carries ?course=)."""
    url = f"/edit/{entity}/{row_id}" if row_id else f"/edit/{entity}/new?course={cid}"
    values = {"course_id": str(cid), **values} if entity in ("unit", "material", "task") else values
    page = post(admin, url, {**values, "step": "preview"})
    if b"before_fp" not in page.data:
        return page                                                     # refused: the form again, with its error
    fp = re.search(rb'name="before_fp" value="([0-9a-f]*)"', page.data).group(1).decode()
    return post(admin, url, {**values, "step": "save", "before_fp": fp})


def titles(admin, cid):
    with admin.application.app_context():
        return [r["title"] for r in get_db().all(
            "SELECT title FROM syllabus_units WHERE course_id = ? AND COALESCE(removed, 0) = 0 ORDER BY position", cid)]


def test_units_are_added_in_order_moved_removed_and_undone(admin):
    tid, pid, cid, lid = a_lesson(admin)
    ids = [a_unit(admin, cid, t) for t in ("Greetings", "Colours", "Numbers")]
    assert titles(admin, cid) == ["Greetings", "Colours", "Numbers"]
    post(admin, f"/units/{ids[2]}/move/up")
    assert titles(admin, cid) == ["Greetings", "Numbers", "Colours"]
    post(admin, f"/units/{ids[0]}/move/up")                              # already first: nothing changes
    assert titles(admin, cid) == ["Greetings", "Numbers", "Colours"]
    page = admin.get(f"/courses/{cid}/learning").data.decode()
    assert "0 of 3 units done" in page and "1. Greetings" in page and "2. Numbers" in page
    post(admin, f"/remove/unit/{ids[1]}")
    assert titles(admin, cid) == ["Greetings", "Numbers"]
    page = admin.get(f"/courses/{cid}/learning").data.decode()
    log_id = int(re.search(r"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}")
    assert titles(admin, cid) == ["Greetings", "Numbers", "Colours"]


def test_copy_from_another_student_makes_a_separate_list(admin):
    tid, pid, cid, lid = a_lesson(admin)
    for t in ("Greetings", "Colours"):
        a_unit(admin, cid, t)
    save_in(admin, "material", cid, {"title": "Workbook", "url": "https://example.com/book", "unit_id": "",
                                     "note": ""})
    pid_b, cid_b = add_student(admin, name="Student B", tutor_id=tid)
    page = admin.get(f"/courses/{cid_b}/learning").data.decode()
    assert "Copy from another student" in page and "(2 units)" in page
    r = post(admin, f"/courses/{cid_b}/learning/copy", {"source": str(cid)})
    assert r.status_code == 302
    assert titles(admin, cid_b) == ["Greetings", "Colours"]
    assert "Workbook" in admin.get(f"/courses/{cid_b}/learning?tab=materials").data.decode()
    with admin.application.app_context():
        uid = get_db().value("SELECT id FROM syllabus_units WHERE course_id = ? ORDER BY position LIMIT 1", cid_b)
    save_in(admin, "unit", cid_b, {"title": "Hello and goodbye", "note": ""}, row_id=uid)
    assert titles(admin, cid_b) == ["Hello and goodbye", "Colours"]
    assert titles(admin, cid) == ["Greetings", "Colours"]                # the first list did not change
    copy_log = re.search(r"/undo/(\d+)", admin.get(f"/courses/{cid_b}/learning").data.decode())
    assert copy_log


def test_a_lesson_report_marks_its_unit_done(admin):
    tid, pid, cid, lid = a_lesson(admin)
    u1 = a_unit(admin, cid, "Greetings")
    a_unit(admin, cid, "Colours")
    form = admin.get(f"/edit/report/{lid}").data.decode()
    assert "1. Greetings" in form                                       # the course's units to pick from
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "Hello", "unit_id": str(u1)},
        row_id=lid)
    page = admin.get(f"/courses/{cid}/learning").data.decode()
    assert "1 of 2 units done" in page and "Taught on" in page
    assert "Greetings" in admin.get(f"/lessons/{lid}").data.decode()


def test_materials_are_links_only(admin):
    tid, pid, cid, lid = a_lesson(admin)
    bad = save_in(admin, "material", cid, {"title": "Book", "url": "C:\\files\\book.pdf", "unit_id": "", "note": ""})
    assert b"Type a link that starts with https://" in bad.data
    ok = save_in(admin, "material", cid, {"title": "Book", "url": "https://example.com/book.pdf", "unit_id": "",
                                          "note": ""})
    assert ok.status_code == 302
    page = admin.get(f"/courses/{cid}/learning?tab=materials").data.decode()
    assert 'href="https://example.com/book.pdf" target="_blank" rel="noopener noreferrer"' in page


def test_a_task_is_handed_in_by_the_student_and_scored_0_to_100(admin, client):
    tid, pid, cid, lid = a_lesson(admin)
    r = save_in(admin, "task", cid, {"title": "Worksheet page 12", "details": "Do 1-10", "due_date": "",
                                     "unit_id": "", "url": ""})
    assert r.status_code == 302
    with admin.application.app_context():
        kid = get_db().value("SELECT id FROM tasks WHERE course_id = ?", cid)
    page = admin.get(f"/courses/{cid}/learning?tab=tasks").data.decode()
    assert "Worksheet page 12" in page and "To do" in page
    assert save_in(admin, "task_handin", cid, {"handed_in": "1"}, row_id=kid).status_code == 403   # not the admin's
    sign_in_with_code(admin, client, f"/students/{pid}", "studentpass1")
    assert "Tasks to do (1)" in client.get("/my-learning").data.decode()
    r = save_in(client, "task_handin", cid, {"handed_in": "1", "student_note": "Done!", "work_url":
                                             "https://example.com/photo"}, row_id=kid)
    assert r.status_code == 302
    assert "Tasks to do (0)" in client.get("/my-learning").data.decode()
    assert save_in(client, "task_score", cid, {"score": "100", "feedback": ""}, row_id=kid).status_code == 403
    assert post(client, f"/units/1/move/up").status_code in (403, 404)
    post(client, "/logout")
    from conftest import keep_csrf
    keep_csrf(admin)
    post(admin, "/login", {"login": "owner@example.com", "password": "secret123"})
    keep_csrf(admin)
    assert "Worksheet page 12" in admin.get("/tasks/to-score").data.decode()
    for wrong in ("101", "-1", "85.5", "abc"):
        bad = save_in(admin, "task_score", cid, {"score": wrong, "feedback": ""}, row_id=kid)
        assert bad.status_code == 200 and b"before_fp" not in bad.data, wrong
    assert save_in(admin, "task_score", cid, {"score": "85", "feedback": "Good work"}, row_id=kid).status_code == 302
    page = admin.get(f"/courses/{cid}/learning?tab=tasks").data.decode()
    assert "Scored" in page and "Score 85" in page and "Average score 85" in page
    assert "Nothing to score." in admin.get("/tasks/to-score").data.decode()


def test_a_task_past_its_due_date_is_late(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    save_in(admin, "task", cid, {"title": "Old task", "details": "", "due_date": "2020-01-01", "unit_id": "",
                                 "url": ""})
    assert "Late" in admin.get(f"/courses/{cid}/learning?tab=tasks").data.decode()


def test_another_tutor_cannot_open_or_change_the_course(admin, client):
    tid, pid, cid, lid = a_lesson(admin)
    a_unit(admin, cid, "Greetings")
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    sign_in_with_code(admin, client, f"/tutors/{other}", "tutorpass2")
    assert client.get(f"/courses/{cid}/learning").status_code == 403
    assert client.get(f"/edit/unit/new?course={cid}").status_code == 403
    assert post(client, f"/courses/{cid}/learning/copy", {"source": str(cid)}).status_code == 403


def test_the_monthly_report_shows_the_units_and_the_scores(admin):
    tid, pid, cid, lid = a_lesson(admin)
    u1 = a_unit(admin, cid, "Greetings")
    a_unit(admin, cid, "Colours")
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "Hello", "unit_id": str(u1)},
        row_id=lid)
    save_in(admin, "task", cid, {"title": "Worksheet", "details": "", "due_date": "", "unit_id": "", "url": ""})
    with admin.application.app_context():
        kid = get_db().value("SELECT id FROM tasks WHERE course_id = ?", cid)
    save_in(admin, "task_score", cid, {"score": "90", "feedback": ""}, row_id=kid)
    page = admin.get(f"/students/{pid}/report?month={today()[:7]}&lang=en").data.decode()
    assert "Units covered this month" in page and "Greetings" in page
    assert "1 of 2 units done" in page and "Worksheet" in page and "Average score" in page and ">90<" in page


def test_the_learning_parts_reach_the_one_excel_copy(admin, app, tmp_path):
    import os
    from io import BytesIO
    from openpyxl import load_workbook
    from capy.excel_export import export, verify
    from test_excel_export import workbook
    from test_tutor_pay import import_bytes
    from test_money_overview import a_plain_lesson
    import_bytes(admin, workbook())
    with app.app_context():
        cid = get_db().value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = 'Ayu'")
    u1 = a_unit(admin, cid, "Greetings")
    a_unit(admin, cid, "<5 words")                                       # an operator-like title still matches
    lid = a_plain_lesson(admin, cid, today())
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "Hello", "unit_id": str(u1)}, row_id=lid)
    save_in(admin, "task", cid, {"title": "Worksheet", "details": "", "due_date": "", "unit_id": "", "url": ""})
    with app.app_context():
        kid = get_db().value("SELECT id FROM tasks WHERE course_id = ?", cid)
    save_in(admin, "task_score", cid, {"score": "80", "feedback": ""}, row_id=kid)
    data = post(admin, "/data/excel").data
    ws = load_workbook(BytesIO(data))["CAPY LESSON REPORTS"]
    values = load_workbook(BytesIO(data), data_only=True)["CAPY LESSON REPORTS"]
    assert ws["J4"].value == "Unit"
    labels = [ws.cell(r, 1).value for r in range(1, ws.max_row + 1)]
    units = labels.index("SYLLABUS UNITS (a unit is done once a lesson report names it)") + 3
    assert ws.cell(units, 5).value == "Greetings" and str(ws.cell(units, 6).value).startswith("=COUNTIFS(")
    assert [values.cell(units, c).value for c in (6, 8)] == [1, "Done"]
    assert values.cell(units + 1, 8).value in ("", None)
    prog = labels.index("SYLLABUS PROGRESS (per course)") + 3
    assert [values.cell(prog, c).value for c in (4, 5, 6)] == [1, 2, 0.5]
    task = labels.index("TASKS AND SCORES (tasks given this year)") + 3
    assert ws.cell(task, 4).value == "Worksheet" and str(ws.cell(task, 9).value).startswith("=IFERROR(AVERAGEIFS(")
    assert values.cell(task, 9).value == 80
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        export(db, first, second)                                       # a copy of a copy
        assert verify(db, second, first) == []


def test_practice_learning_only_in_the_practice_copy_and_removed_with_it(admin, app, tmp_path):
    import os
    from openpyxl import load_workbook
    from capy.excel_export import export, verify
    from test_excel_export import import_it
    from test_practice import add_practice
    from test_payments import ACCOUNT
    import_it(admin)
    add(admin, "account", ACCOUNT)
    add_practice(app)
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM syllabus_units") == 12 and db.value("SELECT COUNT(*) FROM materials") == 3
        from capy.learning import task_state
        from capy import schedule
        states = {task_state(k, schedule.today_in("+7")) for k in db.all("SELECT * FROM tasks")}
        assert states == {"scored", "handed_in", "late", "to_do"}
        assert db.value("SELECT COUNT(*) FROM lessons WHERE unit_id IS NOT NULL") >= 2     # some units done
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        real, practice = str(tmp_path / "real.xlsx"), str(tmp_path / "practice.xlsx")
        export(db, source, real)
        assert verify(db, real, source) == []
        export(db, source, practice, practice=True)
        assert verify(db, practice, source, practice=True) == []
    real_labels = [c.value for c in load_workbook(real)["CAPY LESSON REPORTS"]["A"]]
    assert "TASKS AND SCORES (tasks given this year)" not in real_labels
    practice_labels = [c.value for c in load_workbook(practice)["CAPY LESSON REPORTS"]["A"]]
    assert "SYLLABUS PROGRESS (per course)" in practice_labels and "TASKS AND SCORES (tasks given this year)" in practice_labels
    post(admin, "/data/practice/remove", {"confirm": "yes"})
    with app.app_context():
        db = get_db()
        assert [db.value(f"SELECT COUNT(*) FROM {t}") for t in ("syllabus_units", "materials", "tasks")] == [0, 0, 0]


def test_a_saved_task_cannot_be_moved_to_another_course_through_the_form(admin):
    tid, pid, cid, lid = a_lesson(admin)
    pid_b, cid_b = add_student(admin, name="Student B")
    save_in(admin, "task", cid, {"title": "Worksheet", "details": "", "due_date": "", "unit_id": "", "url": ""})
    with admin.application.app_context():
        kid = get_db().value("SELECT id FROM tasks WHERE course_id = ?", cid)
    r = save_in(admin, "task", cid_b, {"title": "Worksheet 2", "details": "", "due_date": "", "unit_id": "",
                                       "url": ""}, row_id=kid)                  # the form says course B
    assert r.status_code == 302
    with admin.application.app_context():
        assert get_db().one("SELECT course_id, title FROM tasks WHERE id = ?", kid) == {"course_id": cid,
                                                                                       "title": "Worksheet 2"}
