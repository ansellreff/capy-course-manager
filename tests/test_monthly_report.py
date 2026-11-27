"""Milestone 9 (version 0.11): the monthly student report: its numbers (attendance, sessions, revenue / paid /
outstanding like Finance), no tutor notes, who sees what, sharing + Undo, the Students tab, the student's own list,
and the part "per student per month" in CAPY LESSON REPORTS. MADE-UP data only."""
import os
import re
from io import BytesIO
from urllib.parse import unquote

from openpyxl import load_workbook

from capy.db import get_db
from conftest import keep_csrf, post
from test_app import add, add_student, add_tutor, sign_in_with_code
from test_money_overview import a_plain_lesson
from test_tutor_pay import a_lesson, import_bytes, today


def report_of(lid, admin, attendance, **extra):
    add(admin, "report", {"attendance": attendance, "sessions": "1", "topic": extra.get("topic", "x"),
                          "notes": extra.get("notes", ""), "homework": extra.get("homework", "")}, row_id=lid)


def test_the_report_counts_and_shows_the_month_without_the_notes(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                              # present today, Rp 45,000
    report_of(lid, admin, "present", topic="Past tense", homework="Page 12", notes="private remark")
    other = a_plain_lesson(admin, cid, today())
    report_of(other, admin, "absent")
    month = today()[:7]
    page = admin.get(f"/students/{pid}/report?month={month}&lang=en").data.decode()
    assert "Monthly report" in page and "Past tense" in page and "Page 12" in page
    assert "private remark" not in page
    assert "Present 1 · Absent 1 · Excused 0" in page and "Sessions taught: 1" in page
    assert "Rp 45,000" in page and "Outstanding" in page                   # Finance words and rules
    hidden = admin.get(f"/students/{pid}/report?month={month}&lang=en&payments=0").data.decode()
    assert "Outstanding" not in hidden
    indo = admin.get(f"/students/{pid}/report?month={month}&lang=id").data.decode()
    assert "Laporan bulanan" in indo and "Hadir 1" in indo
    assert f"/students/{pid}/report" in admin.get(f"/students/{pid}").data.decode()     # the button on the page


def test_sharing_marks_the_month_and_undo_takes_it_back(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    add(admin, "student", {"name": "Student A", "phone": "0812 3456 7890"}, row_id=pid)
    month = today()[:7]
    tab = admin.get(f"/students/reports?month={month}").data.decode()
    assert "Student A" in tab and "Not shared yet (1)" in tab
    r = post(admin, f"/students/{pid}/report/share", {"month": month})
    assert r.status_code == 302 and r.headers["Location"].startswith("https://wa.me/6281234567890?text=")
    assert "Present 1" in unquote(r.headers["Location"])
    tab = admin.get(f"/students/reports?month={month}").data.decode()
    assert "Not shared yet (0)" in tab
    log_id = int(re.search(r"/undo/(\d+)", tab).group(1))
    post(admin, f"/undo/{log_id}")
    assert "Not shared yet (1)" in admin.get(f"/students/reports?month={month}").data.decode()


def test_a_tutor_sees_only_their_lessons_and_no_payments_a_student_only_their_own(admin, client, app):
    tid, pid, cid, lid = a_lesson(admin)
    report_of(lid, admin, "present", topic="Taught by one")
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    from test_app import add_course
    cid2 = add_course(admin, pid, other)
    l2 = a_plain_lesson(admin, cid2, today())
    report_of(l2, admin, "present", topic="Taught by two")
    pid_b, _ = add_student(admin, name="Student B", tutor_id=other)
    month = today()[:7]
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    page = client.get(f"/students/{pid}/report?month={month}").data.decode()
    assert "Taught by one" in page and "Taught by two" not in page and "Outstanding" not in page
    assert client.get(f"/students/{pid_b}/report").status_code == 403          # not their student
    keep_csrf(admin)
    post(admin, "/login", {"login": "owner@example.com", "password": "secret123"})
    keep_csrf(admin)
    sign_in_with_code(admin, client, f"/students/{pid}", "studentpass1")
    mine = client.get("/my-reports").data.decode()
    assert f"/students/{pid}/report?month={month}" in mine
    assert "Taught by two" in client.get(f"/students/{pid}/report?month={month}").data.decode()
    assert client.get(f"/students/{pid_b}/report").status_code == 403         # not their own
    assert post(client, f"/students/{pid}/report/share", {"month": month}).status_code == 403


def test_the_months_reach_the_one_excel_copy(admin, app, tmp_path):
    from capy.excel_export import export, verify
    from test_excel_export import workbook
    import_bytes(admin, workbook())
    with app.app_context():
        db = get_db()
        cid = db.value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = 'Ayu'")
        pid = db.value("SELECT user_id FROM students WHERE id = ?", cid)
    lid = a_plain_lesson(admin, cid, today())
    report_of(lid, admin, "present", topic="Past tense")
    l2 = a_plain_lesson(admin, cid, today())
    report_of(l2, admin, "excused")
    post(admin, f"/students/{pid}/report/share", {"month": today()[:7]})
    wb = load_workbook(BytesIO(post(admin, "/data/excel").data))
    ws = wb["CAPY LESSON REPORTS"]
    labels = [ws.cell(r, 1).value for r in range(1, ws.max_row + 1)]
    title = labels.index("PER STUDENT PER MONTH (monthly reports)") + 1
    assert [ws.cell(title + 1, c).value for c in range(1, 9)] == ["Student", "Month", "Lessons", "Present", "Absent",
                                                                  "Excused", "Sessions", "Report shared on"]
    line = title + 2
    assert ws.cell(line, 1).value == "Ayu" and str(ws.cell(line, 3).value).startswith("=COUNTIFS(")
    values = load_workbook(BytesIO(post(admin, "/data/excel").data), data_only=True)["CAPY LESSON REPORTS"]
    assert [values.cell(line, c).value for c in (3, 4, 6, 7)] == [2, 1, 1, 1] and values.cell(line, 8).value
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        export(db, first, second)
        assert verify(db, second, first) == []
