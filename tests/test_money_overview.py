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
    """The amount shown with a figure's name on a Finance page: an income statement line, a key figure or a line of
    the operating figures."""
    for pattern in (r"(?:</a>)?\s*(?:<span class=\"st-src\">[^<]*</span>)?\s*</div>\s*<div class=\"st-amount[^\"]*\">([^<]+)",
                    r"</div>\s*<div class=\"value[^\"]*\">([^<]+)",
                    r"(?:</a>|</strong>)*</dt><dd[^>]*>(?:<strong>)?([^<]+)"):
        m = re.search(">" + re.escape(label) + pattern, page)
        if m:
            return m.group(1).strip()
    raise AssertionError(f"{label} not on the page")


def test_revenue_gross_profit_outstanding_cash_and_prepaid(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # one lesson today, Present: Rp 45,000
    month = today()[:7]
    page = admin.get(f"/money?period={month}").data.decode()
    assert numbers(page, "Revenue") == "Rp 45,000"
    assert numbers(page, "Gross profit") == "Rp 5,000"          # 45,000 - tutor fee 40,000
    assert numbers(page, "Outstanding") == "Rp 45,000"
    owing = admin.get(f"/money/receivables?period={month}").data.decode()
    assert "Student A" in owing and "Rp 45,000" in owing and "/payments/reminders" in owing
    assert "wa.me" not in owing                                 # reminders are sent from one place only
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=lid)          # paid by hand
    page = admin.get(f"/money?period={month}").data.decode()
    assert numbers(page, "Cash received") == "Rp 45,000" and numbers(page, "Outstanding") == "Rp 0"
    assert "Nothing outstanding" in admin.get("/money/receivables?scope=all").data.decode()
    future = (date.fromisoformat(today()) + timedelta(days=40)).isoformat()
    fid = a_plain_lesson(admin, cid, future)
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=fid)          # prepaid
    page = admin.get(f"/money?period={month}").data.decode()
    assert numbers(page, "Revenue") == "Rp 45,000"                                         # not revenue yet
    assert numbers(page, "Prepaid") == "Rp 45,000"
    assert numbers(page, "Cash received") == "Rp 90,000"
    cash = admin.get(f"/money/cash?period={month}").data.decode()
    assert "Payments received" in cash and f"/lessons/{fid}" in cash                      # the prepaid lesson
    add(admin, "bonus", {"tutor_id": str(tid), "day": today(), "pay": "100000", "note": "Bonus"})
    page = admin.get(f"/money?period={month}").data.decode()
    assert numbers(page, "Gross profit") == "Rp -95,000"        # a bonus counts minus (RECORDS Q)


def test_a_correction_lowers_what_the_student_owes(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # owes Rp 45,000
    add(admin, "correction", {"tutor_id": str(tid), "day": today(), "student_id": str(cid), "sessions": "-1",
                              "pay": "", "note": "Counted once too often"})
    page = admin.get(f"/money?period={today()[:7]}").data.decode()
    assert numbers(page, "Revenue") == "Rp 0"
    assert numbers(page, "Outstanding") == "Rp 0"               # never more owed than billed
    assert "Nothing outstanding" in admin.get("/money/receivables?scope=all").data.decode()


def test_a_no_show_is_not_revenue(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    yesterday = (date.fromisoformat(today()) - timedelta(days=1)).isoformat()
    a_plain_lesson(admin, cid, yesterday)                      # took place? not reported, not paid: a no show
    page = admin.get(f"/money?period={yesterday[:7]}").data.decode()
    assert numbers(page, "Unpaid no-shows") == "1 lesson(s)"
    assert numbers(admin.get(f"/money?period={today()[:7]}").data.decode(), "Revenue") == "Rp 45,000"


def test_one_period_for_every_tab_the_year_and_the_old_addresses(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    month, year = today()[:7], today()[:4]
    page = admin.get(f"/money/revenue?period={month}").data.decode()
    for tab in ("/money?", "/money/revenue?", "/money/receivables?", "/money/expenses?", "/money/cash?"):
        assert f'href="{tab}period={month}"' in page, tab                   # the period stays between tabs
    assert f'href="/money/revenue?period={year}' in page                    # the Month | Year switch
    yp = admin.get(f"/money?period={year}").data.decode()
    assert f"Income statement {year}" in yp and f"/money/revenue?period={month}" in yp   # a month's cell opens it
    students = admin.get(f"/money/revenue?period={year}&view=student").data.decode()
    assert "Student A" in students and "Rp 45,000" in students
    rows = admin.get(f"/money/revenue?period={month}&view=rows").data.decode()
    assert f"/lessons/{lid}" in rows and f"/tutor-pay/{tid}/{month}" in admin.get(f"/money/revenue?period={month}").data.decode()
    for old, new in ((f"/money/year?year={year}", f"/money?period={year}"),
                     (f"/money/students?month={month}", f"/money/revenue?period={month}&view=student"),
                     ("/money/owing", "/money/receivables?scope=all"),
                     (f"/money/details?month={month}", f"/money/revenue?period={month}")):
        assert admin.get(old).headers["Location"].endswith(new), old
    assert admin.get("/money?period=nonsense").status_code == 404
    for url in (f"/money?period={month}", f"/money?period={year}", f"/money/revenue?period={month}",
                "/money/receivables", "/money/cash", "/money/expenses", "/students"):   # Excel: only on Data
        page = admin.get(url).data.decode()
        assert "/data/excel" not in page and ".csv" not in page and "/money/export" not in page, url
    assert 'action="/data/excel"' in admin.get("/data/").data.decode()
    assert admin.get("/students.csv").status_code == 404


def test_receivables_by_age(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                       # today: 0 days
    old = (date.fromisoformat(today()) - timedelta(days=40)).isoformat()
    oid = a_plain_lesson(admin, cid, old)
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "x"}, row_id=oid)
    page = admin.get("/money/receivables?scope=all").data.decode()
    assert "Over 30 days" in page and "oldest: 40 day(s)" in page and "badge-age-31" in page


def billed_sheet(copy_bytes):
    """The sheet CAPY FINANCE of an updated copy: (formulas, starting values) as openpyxl reads them."""
    return (load_workbook(BytesIO(copy_bytes))["CAPY FINANCE"],
            load_workbook(BytesIO(copy_bytes), data_only=True)["CAPY FINANCE"])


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
    assert wb_names.count("CAPY FINANCE") == 1 and not [n for n in wb_names if "MONEY" in n]   # renamed, once
    rows = {ws[f"A{i}"].value: i for i in range(1, ws.max_row + 1)}
    billed = rows["Revenue IDR (RECORDS: Students paid)"]
    assert ws[f"K{billed}"].value == "='CAPYCOURSE RECORDS'!AQ114"           # October: from RECORDS, live
    assert values[f"K{billed}"].value == 60000                               # the app's number to start with
    assert "SUMIFS" in str(ws[f"K{rows['Cash received IDR (RECORDS: Received, by the day received)']}"].value)
    gross, opex, net = (rows["Gross profit IDR (RECORDS: CapyCourse keeps)"],
                        rows["Operating expenses IDR (CAPY EXPENSES)"],
                        rows["Net income IDR (gross profit − operating expenses)"])
    assert gross < opex < net < rows["Operating figures"] < rows["Sessions"]          # the income statement first
    assert ws[f"K{net}"].value == f"=K{gross}-K{opex}"
    assert rows["1 · ACCOUNT BALANCES (starting balance + total deposits − total withdrawals = current balance)"] == 4
    assert rows["2 · INCOME STATEMENT PER MONTH (RECORDS rows 114-122, CAPY EXPENSES)"] > 4
    assert ws[f"N{billed}"].value == f"=SUM(B{billed}:M{billed})"
    assert ws["A1"].value.startswith("CAPY FINANCE") and ws["A1"].font.b and ws["A1"].fill.fill_type == "solid"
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
        assert z.read("xl/workbook.xml").decode().count('name="CAPY FINANCE"') == 1
        assert "CAPY FINANCE" in sheet_paths(z)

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
    for url in ("/money", "/money/revenue", "/money/receivables", "/money/expenses", "/money/cash", "/money/year",
                "/data/"):
        assert client.get(url).status_code == 403, url
    assert post(client, "/data/excel").status_code == 403              # the Excel file: the admin tutor only


def test_a_correction_with_received_counts_as_received_like_the_excel(admin):
    """Checked in Excel itself (27 Nov 2026): RECORDS counts Received ✓ on a correction of a student as received
    (not owed); the app follows it."""
    from test_tutor_pay import import_bytes
    import_bytes(admin, changed_workbook(**{"CAPYCOURSE LESSONS!B7": 46301, "CAPYCOURSE LESSONS!C7": "Ayu",
                                            "CAPYCOURSE LESSONS!D7": "Correction", "CAPYCOURSE LESSONS!E7": 1,
                                            "CAPYCOURSE LESSONS!M7": "✓"}))
    page = admin.get("/money?period=2026-10").data.decode()
    assert numbers(page, "Cash received") == "Rp 60,000"         # the correction with ✓
    assert numbers(page, "Outstanding") == "Rp 60,000"           # the lesson without ✓
