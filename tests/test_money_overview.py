"""Milestone 6 (version 0.8): the money overview with the Excel's own rules (RECORDS O, P, Q and rows 114-126):
billed = lessons that took place, paid in advance on its own line, still owed, received per account, kept = billed
- teacher's pay, the Excel download, the check against the Excel, admin only. MADE-UP data only."""
import re
from datetime import date, timedelta
from io import BytesIO

from openpyxl import load_workbook

from conftest import post
from test_app import add, last_id, sign_in_with_code
from test_tutor_pay import a_lesson, changed_workbook, today


def a_plain_lesson(admin, cid, day):
    r = add(admin, "lesson", {"student_id": str(cid), "tutor_id": "", "day": day, "start_time": "08:00",
                              "minutes": "60", "tz": "+7", "status": "scheduled", "price": "", "note": ""})
    return last_id(r)


def numbers(page: str, label: str) -> str:
    """The text right after a line's label on the month page."""
    return re.search(re.escape(label) + r"(?:</strong>)?</dt><dd[^>]*>(?:<strong>)?([^<]+)", page).group(1)


def test_billed_kept_owed_received_and_paid_in_advance(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # one lesson today, Present: Rp 45,000
    month = today()[:7]
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "Students paid (billed)") == "Rp 45,000"
    assert numbers(page, "CapyCourse kept") == "Rp 5,000"       # 45,000 - teacher's pay 40,000
    assert "Rp 45,000" in numbers(page, "Still owed")
    owing = admin.get("/money/owing").data.decode()
    assert "Student A" in owing and "https://wa.me/?text=" in owing and "Rp 45,000" in owing
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=lid)          # paid by hand
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "Received") == "Rp 45,000" and "Rp 0" in numbers(page, "Still owed")
    assert "Nobody owes anything" in admin.get("/money/owing").data.decode()
    future = (date.fromisoformat(today()) + timedelta(days=40)).isoformat()
    fid = a_plain_lesson(admin, cid, future)
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=fid)          # paid in advance
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "Students paid (billed)") == "Rp 45,000"                          # not billed yet
    assert "Rp 45,000" in numbers(page, "Paid in advance (lessons still to come)")
    assert numbers(page, "Received") == "Rp 90,000"
    add(admin, "bonus", {"tutor_id": str(tid), "day": today(), "pay": "100000", "note": "Bonus"})
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "CapyCourse kept") == "Rp -95,000"     # a bonus counts minus (RECORDS Q)


def test_a_correction_lowers_what_the_student_owes(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # owes Rp 45,000
    add(admin, "correction", {"tutor_id": str(tid), "day": today(), "student_id": str(cid), "sessions": "-1",
                              "pay": "", "note": "Counted once too often"})
    page = admin.get(f"/money?month={today()[:7]}").data.decode()
    assert numbers(page, "Students paid (billed)") == "Rp 0"
    assert "Rp 0" in numbers(page, "Still owed")                # never more owed than billed
    assert "Nobody owes anything" in admin.get("/money/owing").data.decode()


def test_a_no_show_is_not_billed(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    yesterday = (date.fromisoformat(today()) - timedelta(days=1)).isoformat()
    a_plain_lesson(admin, cid, yesterday)                      # took place? not reported, not paid: a no show
    month = yesterday[:7]
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "No show · not paid") == "1 lesson(s)"
    assert numbers(admin.get(f"/money?month={today()[:7]}").data.decode(), "Students paid (billed)") == "Rp 45,000"


def test_year_students_and_the_excel_download(admin, app):
    a_lesson(admin)
    month, year = today()[:7], today()[:4]
    assert admin.get(f"/money/year?year={year}").status_code == 200
    students = admin.get(f"/money/students?month={month}").data.decode()
    assert "Student A" in students and "Rp 45,000" in students
    r = admin.get(f"/money/export.xlsx?month={month}")
    assert r.status_code == 200 and r.headers["Content-Disposition"].endswith(f"capycourse_money_{month}.xlsx")
    wb = load_workbook(BytesIO(r.data))
    summary = {row[0]: row[1] for row in wb["Summary"].iter_rows(min_row=2, values_only=True)}
    assert summary["Students paid (billed)"] == 45000 and summary["CapyCourse kept"] == 5000
    assert wb["Lessons"].max_row == 2 and "Students" in wb.sheetnames and "Accounts" in wb.sheetnames
    yearly = load_workbook(BytesIO(admin.get(f"/money/export.xlsx?year={year}").data))
    assert yearly["Summary"].max_column == 14                   # label + 12 months + total


def test_the_import_checks_the_money_against_the_excel(admin):
    same = changed_workbook(**{"CAPYCOURSE RECORDS!AG114": "Students paid IDR", "CAPYCOURSE RECORDS!AQ114": 60000,
                               "CAPYCOURSE RECORDS!AQ115": 55000, "CAPYCOURSE RECORDS!AQ116": 0,
                               "CAPYCOURSE RECORDS!AQ117": 5000})
    page = post(admin, "/data/import", {"workbook": (BytesIO(same), "copy.xlsx")}, content_type="multipart/form-data")
    assert b"Money check: the app" in page.data
    wrong = changed_workbook(**{"CAPYCOURSE RECORDS!AG114": "Students paid IDR", "CAPYCOURSE RECORDS!AQ114": 50000,
                                "CAPYCOURSE RECORDS!AQ115": 55000, "CAPYCOURSE RECORDS!AQ117": 5000})
    page = post(admin, "/data/import", {"workbook": (BytesIO(wrong), "copy.xlsx")}, content_type="multipart/form-data")
    assert b"The money check found 1 difference" in page.data and b"2026-10" in page.data


def test_only_the_admin_tutor_sees_the_money(admin, client):
    tid, pid, *_ = a_lesson(admin)
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    for url in ("/money", "/money/year", "/money/students", "/money/owing", "/money/export.xlsx"):
        assert client.get(url).status_code == 403, url
