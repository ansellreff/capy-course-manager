"""Milestone 7 (version 0.9): payment reminders (one list, stages, mark as sent + undo), the payment rule (warn /
pause), sharing a lesson report with the student, and all of it in the one updated Excel copy. MADE-UP data only."""
import os
import re
import zipfile
from datetime import date, timedelta
from io import BytesIO
from urllib.parse import unquote

from openpyxl import load_workbook

from capy.db import get_db
from conftest import keep_csrf, post
from test_app import add, last_id, sign_in_with_code
from test_money_overview import a_plain_lesson
from test_tutor_pay import a_lesson, today


def days_from_today(n: int) -> str:
    return (date.fromisoformat(today()) + timedelta(days=n)).isoformat()


def held(admin, cid, days_ago: int, **report) -> int:
    """A lesson n days ago, reported Present."""
    lid = a_plain_lesson(admin, cid, days_from_today(-days_ago))
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "x", **report}, row_id=lid)
    return lid


def test_reminders_come_in_stages_one_card_per_student_and_can_be_undone(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                      # held today: owed, nothing due yet
    a_plain_lesson(admin, cid, days_from_today(3))           # coming in 3 days, not paid
    held(admin, cid, 3)                                       # held 3 days ago, still owed
    page = admin.get("/payments/reminders").data.decode()
    assert page.count('class="card reminder-card"') == 1      # one card for the student
    assert "3 days before" in page and "3 days late" in page
    assert "https://wa.me/?text=" in page
    text = unquote(re.search(r'href="https://wa.me/\?text=([^"]+)"', page).group(1))
    assert "Please pay these coming lessons" in text and "took place and are not paid" in text
    pairs = re.search(r'name="pairs" value="([^"]+)"', page).group(1)
    r = post(admin, f"/payments/reminders/{pid}/sent", {"pairs": pairs, "amount": "90000"}, follow_redirects=True)
    assert b"marked as sent" in r.data and b"Due today: 0" in r.data and b"Sent reminders" in r.data
    log_id = int(re.search(rb"/undo/(\d+)", r.data).group(1))
    post(admin, f"/undo/{log_id}")
    assert "Due today: 1" in admin.get("/payments/reminders").data.decode()
    with app.app_context():                                   # a stage switched off does not appear
        db = get_db()
        db.set_setting("remind_before", 0)
        db.set_setting("remind_late3", 0)
        db.commit()
    page = admin.get("/payments/reminders").data.decode()
    assert "Due today: 0" in page and "Owe, nothing due today: 1" in page     # still owes: Remind now


def test_the_payment_rule_warns_then_pauses_and_lets_go_when_paid(admin, client, app):
    tid, pid, cid, lid = a_lesson(admin)
    old = held(admin, cid, 9)                                  # 9 days late: over the 7 days
    coming = a_plain_lesson(admin, cid, days_from_today(5))
    assert "Students with payment overdue: 1" in admin.get("/").data.decode()
    lesson = admin.get(f"/lessons/{coming}").data.decode()
    assert "Payment overdue" in lesson                          # warn: a badge, the lesson as it is
    with app.app_context():
        db = get_db()
        db.set_setting("payment_rule", "pause")
        db.commit()
    assert "Paused · payment overdue" in admin.get(f"/lessons/{coming}").data.decode()
    sign_in_with_code(admin, client, f"/students/{pid}", "studentpass1")
    home = client.get("/").data.decode()
    assert "Payment overdue" in home and "your coming lessons are paused" in home
    pay = client.get("/pay").data.decode()
    assert "already took place" in pay                          # the owed lessons can be paid here
    post(admin, "/login", {"login": "owner@example.com", "password": "secret123"})
    keep_csrf(admin)
    for x in (old, lid):
        add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=x)
    assert "Paused" not in admin.get(f"/lessons/{coming}").data.decode()      # paid: back by itself


def test_no_parent_field_student_and_parents_share_one_account(admin):
    """Owner: student and parents use the same student account, so nothing asks for or shows a parent."""
    for path in ("/edit/student/new", "/students"):
        page = admin.get(path).data.decode().lower()
        assert "parent" not in page, path


def test_a_report_is_shared_with_the_student_without_the_notes(admin, client, app):
    tid, pid, cid, lid = a_lesson(admin)
    add(admin, "student", {"name": "Student A", "phone": "0812 3456 7890"}, row_id=pid)
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "Past tense", "homework": "Page 12",
                          "notes": "private remark for the owner"}, row_id=lid)
    r = post(admin, f"/lessons/{lid}/share")
    assert r.status_code == 302 and r.headers["Location"].startswith("https://wa.me/6281234567890?text=")
    text = unquote(r.headers["Location"])
    assert "Past tense" in text and "Page 12" in text and "private remark" not in text
    page = admin.get(f"/lessons/{lid}").data.decode()
    assert "Shared with student" in page and "parent" not in page.lower()
    sign_in_with_code(admin, client, f"/students/{pid}", "studentpass1")
    assert post(client, f"/lessons/{lid}/share").status_code == 403


def test_only_the_admin_tutor_sends_reminders(admin, client):
    tid, pid, *_ = a_lesson(admin)
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    assert client.get("/payments/reminders").status_code == 403
    assert post(client, f"/payments/reminders/{pid}/sent", {"pairs": "lesson:1:before"}).status_code == 403


def test_reminders_reports_and_the_rule_reach_the_one_excel_copy(admin, app, tmp_path):
    from capy.excel_export import export, verify
    from test_tutor_pay import import_bytes
    from test_excel_export import workbook
    import_bytes(admin, workbook())
    with app.app_context():
        cid = get_db().value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = 'Ayu'")
    lid = held(admin, cid, 4, homework="Read chapter 2")
    post(admin, f"/lessons/{lid}/share")
    page = admin.get("/payments/reminders").data.decode()
    pid = re.search(r'/payments/reminders/(\d+)/sent', page).group(1)
    pairs = re.search(r'name="pairs" value="([^"]+)"', page).group(1)
    post(admin, f"/payments/reminders/{pid}/sent", {"pairs": pairs, "amount": "60000"})
    r = post(admin, "/data/excel")
    wb = load_workbook(BytesIO(r.data))
    assert wb.sheetnames.count("CAPY LESSON REPORTS") == 1 and wb.sheetnames.count("CAPY BILLED MONEY") == 1
    rep = wb["CAPY LESSON REPORTS"]
    assert [rep.cell(4, c).value for c in range(1, 4)] == ["Date", "Teacher", "Student"]
    assert rep["C5"].value == "Ayu" and rep["H5"].value == "Read chapter 2" and rep["I5"].value is not None
    assert rep.freeze_panes == "A5" and rep["A1"].fill.fill_type == "solid"
    setup = wb["CAPYCOURSE SETUP"]
    assert setup["AB23"].value == "Payment rule" and setup["AC23"].value == "Warn" and setup["AC24"].value == 7
    assert "3 days late" in setup["AC25"].value
    money = wb["CAPY BILLED MONEY"]
    labels = [money.cell(i, 1).value for i in range(1, money.max_row + 1)]
    assert "Payment reminders sent and the payment rule" in labels and "Ayu" in labels
    assert any(str(x).startswith("7 · FROM THE APP") for x in labels)
    with app.app_context():                                     # the check, and a copy of a copy
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        export(db, first, second)
        assert verify(db, second, first) == []
    with zipfile.ZipFile(second) as z:
        assert z.read("xl/workbook.xml").decode().count('name="CAPY LESSON REPORTS"') == 1
    page = post(admin, "/data/import", {"workbook": (open(second, "rb"), "copy.xlsx")},
                content_type="multipart/form-data")
    assert page.status_code == 200                              # the copy reads back (the rule's words too)
