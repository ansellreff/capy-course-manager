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
    return re.search(re.escape(label) + r"(?:</a>|</strong>)*</dt><dd[^>]*>(?:<strong>)?([^<]+)", page).group(1)


def test_billed_kept_owed_received_and_paid_in_advance(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # one lesson today, Present: Rp 45,000
    month = today()[:7]
    page = admin.get(f"/money?month={month}").data.decode()
    assert numbers(page, "Students paid (billed)") == "Rp 45,000"
    assert numbers(page, "CapyCourse kept") == "Rp 5,000"       # 45,000 - teacher's pay 40,000
    assert "Rp 45,000" in numbers(page, "Still owed")
    owing = admin.get("/money/owing").data.decode()
    assert "Student A" in owing and "Rp 45,000" in owing and "/payments/reminders" in owing
    assert "wa.me" not in owing                                 # reminders are sent from one place only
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


def test_year_and_per_student_pages(admin, app):
    a_lesson(admin)
    month, year = today()[:7], today()[:4]
    assert admin.get(f"/money/year?year={year}").status_code == 200
    students = admin.get(f"/money/students?month={month}").data.decode()
    assert "Student A" in students and "Rp 45,000" in students
    for url in (f"/money?month={month}", f"/money/year?year={year}", f"/money/students?month={month}",
                "/money/owing", "/students"):                           # the Excel download: only on Data
        page = admin.get(url).data.decode()
        assert "/data/excel" not in page and ".csv" not in page and "/money/export" not in page, url
    assert 'action="/data/excel"' in admin.get("/data/").data.decode()
    assert admin.get("/students.csv").status_code == 404


def billed_sheet(copy_bytes):
    """The sheet CAPY BILLED MONEY of an updated copy: (formulas, starting values) as openpyxl reads them."""
    return (load_workbook(BytesIO(copy_bytes))["CAPY BILLED MONEY"],
            load_workbook(BytesIO(copy_bytes), data_only=True)["CAPY BILLED MONEY"])


def test_the_money_is_one_formatted_sheet_in_the_updated_excel(admin, app, tmp_path):
    import os
    from capy.db import get_db
    from capy.excel_export import export, sheet_paths, verify
    import zipfile
    from test_tutor_pay import import_bytes
    block = changed_workbook(**{"CAPYCOURSE RECORDS!AG114": "Students paid IDR", "CAPYCOURSE RECORDS!AG125": "Account"})
    import_bytes(admin, block)
    r = post(admin, "/data/excel")
    assert r.status_code == 200
    ws, values = billed_sheet(r.data)
    wb_names = load_workbook(BytesIO(r.data)).sheetnames
    assert wb_names.count("CAPY BILLED MONEY") == 1 and len([n for n in wb_names if "MONEY" in n]) == 1
    rows = {ws[f"A{i}"].value: i for i in range(1, ws.max_row + 1)}
    billed = rows["Students paid IDR (billed)"]
    assert ws[f"K{billed}"].value == "='CAPYCOURSE RECORDS'!AQ114"           # October: from RECORDS, live
    assert values[f"K{billed}"].value == 60000                               # the app's number to start with
    assert "SUMIFS" in str(ws[f"K{rows['Received IDR (lessons taken place, by the day received)']}"].value)
    assert ws[f"N{billed}"].value == f"=SUM(B{billed}:M{billed})"
    assert ws["A1"].value.startswith("CAPY BILLED MONEY") and ws["A1"].font.b and ws["A1"].fill.fill_type == "solid"
    assert ws[f"K{billed}"].number_format.startswith('"Rp "') and ws[f"A{billed}"].border.left.style == "thin"
    assert ws.freeze_panes == "B1" and ws.page_setup.orientation == "landscape"
    assert "Ayu" in [ws[f"A{i}"].value for i in range(1, ws.max_row + 1)]   # per student
    with app.app_context():                                                    # a copy of a copy: still one sheet
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        export(db, first, second)
        assert verify(db, second, first) == []
    with zipfile.ZipFile(second) as z:
        assert z.read("xl/workbook.xml").decode().count('name="CAPY BILLED MONEY"') == 1
        assert "CAPY BILLED MONEY" in sheet_paths(z)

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
    for url in ("/money", "/money/year", "/money/students", "/money/owing", "/data/"):
        assert client.get(url).status_code == 403, url
    assert post(client, "/data/excel").status_code == 403              # the Excel file: the admin tutor only


def test_every_number_opens_how_it_adds_up(admin, client):
    """Owner, 27 Nov 2026: tapping CapyCourse kept (and every other number) shows where it comes from."""
    tid, pid, cid, lid = a_lesson(admin)                       # Rp 45,000 billed, Rp 40,000 pay, Rp 5,000 kept
    month = today()[:7]
    page = admin.get(f"/money?month={month}").data.decode()
    assert f'href="/money/details?month={month}#kept"' in page and f"/money/details?month={month}#received" in page
    d = admin.get(f"/money/details?month={month}").data.decode()
    assert "How the month adds up" in d and "= CapyCourse kept" in d
    assert "Rp 45,000" in d and "Rp 40,000" in d and "Rp 5,000" in d          # billed − pay = kept
    assert f"/tutor-pay/{tid}/{month}" in d and f"/lessons/{lid}" in d       # the tutor's month, the lesson itself
    year = admin.get(f"/money/year?year={month[:4]}").data.decode()
    assert f"/money/details?month={month}#kept" in year
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    assert client.get("/money/details").status_code == 403

def test_a_correction_with_received_counts_as_received_like_the_excel(admin):
    """Checked in Excel itself (27 Nov 2026): RECORDS counts Received ✓ on a correction of a student as received
    (not owed); the app follows it."""
    from test_tutor_pay import import_bytes
    import_bytes(admin, changed_workbook(**{"CAPYCOURSE LESSONS!B7": 46301, "CAPYCOURSE LESSONS!C7": "Ayu",
                                            "CAPYCOURSE LESSONS!D7": "Correction", "CAPYCOURSE LESSONS!E7": 1,
                                            "CAPYCOURSE LESSONS!M7": "✓"}))
    page = admin.get("/money?month=2026-10").data.decode()
    assert numbers(page, "Received</a>") == "Rp 60,000"           # the correction with ✓
    assert "Rp 60,000" in numbers(page, "Still owed</a>")         # the lesson without ✓