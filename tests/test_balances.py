"""Version 0.10 (owner, 27 Nov 2026): the sheet's new name CAPY FINANCE, the practice copy of the Excel (a choice on
the Data page), and each account's opening balance -> the actual balance now (app, Setup BH:BJ, CAPY FINANCE part
4). MADE-UP data only."""
import os
import re
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy.db import get_db
from conftest import post
from test_app import add
from test_tutor_pay import a_lesson, import_bytes, today

ACCOUNT = {"name": "Made-up Bank IDR", "bank": "Made-up Bank", "account_number": "123", "holder": "Made Up",
           "currency": "IDR", "show_students": "1", "note": ""}


def source_of(app):
    src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
    return os.path.join(src_dir, sorted(os.listdir(src_dir))[0])


def test_the_opening_balance_gives_the_balance_now(admin, app):
    add(admin, "account", {**ACCOUNT, "opening_balance": "1.000.000", "opening_date": "2026-01-01"})
    tid, pid, cid, lid = a_lesson(admin)
    with app.app_context():
        acc = get_db().value("SELECT id FROM payment_accounts WHERE name = ?", ACCOUNT["name"])
    add(admin, "lesson_pay", {"pay_status": "paid", "paid_into": ACCOUNT["name"], "pay_note": ""}, row_id=lid)
    add(admin, "expense", {"day": today(), "category": "Rent", "what": "Room", "amount": "100000",
                           "paid_from": ACCOUNT["name"], "note": ""})
    page = admin.get("/money/cash").data.decode()
    assert "Rp 1,000,000" in page and "Rp 945,000" in page          # 1,000,000 + 45,000 − 100,000
    assert "Rp 945,000" in admin.get("/money").data.decode()        # the same on the Overview
    page = post(admin, f"/edit/account/{acc}", {**ACCOUNT, "opening_balance": "500000", "opening_date": "",
                                                "step": "preview"}).data
    assert b"Type the date of the opening balance." in page
    assert b"Opening balance Rp 1,000,000" in admin.get("/settings").data


def test_opening_balances_and_the_balance_in_the_excel_and_back(admin, app, tmp_path):
    from capy.excel_export import export, verify
    from test_excel_export import workbook
    import_bytes(admin, workbook())
    add(admin, "account", {**ACCOUNT, "opening_balance": "2000000", "opening_date": "2026-01-01"})
    r = post(admin, "/data/excel")
    wb = load_workbook(BytesIO(r.data))
    setup = wb["CAPYCOURSE SETUP"]
    assert [setup.cell(5, c).value for c in range(60, 63)] == ["Account (opening balance)",
                                                               "Opening balance (account currency)", "Balance date"]
    row = next(r for r in range(6, 26) if setup.cell(r, 60).value == ACCOUNT["name"])
    assert setup.cell(row, 61).value == 2000000 and setup.cell(row, 62).value is not None
    fin = wb["CAPY FINANCE"]
    labels = [fin.cell(i, 1).value for i in range(1, fin.max_row + 1)]
    arow = labels.index(ACCOUNT["name"]) + 1
    assert str(fin.cell(arow, 9).value).startswith("=IF(") and "BH" in str(fin.cell(arow, 3).value)
    values = load_workbook(BytesIO(r.data), data_only=True)["CAPY FINANCE"]
    assert values.cell(arow, 9).value == 2000000                    # nothing in or out yet
    setup.cell(row, 61).value = 2500000                             # typed in the Excel ...
    out = BytesIO()
    wb.save(out)                                                    # a made-up test copy only
    import_bytes(admin, out.getvalue())                             # ... comes back into the app
    with app.app_context():
        db = get_db()
        assert db.value("SELECT opening_balance FROM payment_accounts WHERE name = ?", ACCOUNT["name"]) == 2500000
        first = str(tmp_path / "first.xlsx")
        export(db, source_of(app), first)
        assert verify(db, first, source_of(app)) == []


def test_the_sheet_is_renamed_in_a_copy_of_an_old_copy(admin, app, tmp_path):
    from capy.excel_export import export, verify
    from test_excel_export import workbook
    import_bytes(admin, workbook())
    with app.app_context():
        db = get_db()
        first, old, second = (str(tmp_path / n) for n in ("first.xlsx", "old.xlsx", "second.xlsx"))
        export(db, source_of(app), first)
        with zipfile.ZipFile(first) as z, zipfile.ZipFile(old, "w", zipfile.ZIP_DEFLATED) as zo:
            for i in z.infolist():                                  # make it look like a copy of 0.8-0.10
                data = z.read(i.filename)
                if i.filename == "xl/workbook.xml":
                    data = data.replace(b'name="CAPY FINANCE"', b'name="CAPY BILLED MONEY"')
                zo.writestr(i.filename, data)
        export(db, old, second)
        assert verify(db, second, old) == []
    with zipfile.ZipFile(second) as z:
        wb = z.read("xl/workbook.xml").decode()
    assert wb.count('name="CAPY FINANCE"') == 1 and "CAPY BILLED MONEY" not in wb


def test_the_practice_copy_has_the_practice_data_and_the_real_copy_stays(admin, app):
    from test_excel_export import workbook
    from test_practice import add_practice
    import_bytes(admin, workbook())
    add(admin, "account", ACCOUNT)
    add_practice(app)
    assert b'name="practice"' in admin.get("/data/").data            # the switch on the Data page
    real = post(admin, "/data/excel")
    practice = post(admin, "/data/excel", {"practice": "1"})
    assert "_practice.xlsx" in practice.headers["Content-Disposition"]
    assert "_practice" not in real.headers["Content-Disposition"]
    rwb, pwb = load_workbook(BytesIO(real.data)), load_workbook(BytesIO(practice.data))
    names = lambda wb: {wb["CAPYCOURSE SETUP"].cell(r, 1).value for r in range(6, 56)}
    assert "Practice Tutor Maya" in names(pwb) and "Practice Tutor Maya" not in names(rwb)
    assert "PRACTICE COPY" in pwb["CAPY FINANCE"]["A1"].value and "PRACTICE" not in rwb["CAPY FINANCE"]["A1"].value
    whats = lambda wb: [wb["CAPY EXPENSES"].cell(r, 3).value for r in range(5, 30) if wb["CAPY EXPENSES"].cell(r, 3).value]
    assert any("(practice)" in w for w in whats(pwb)) and not any("(practice)" in w for w in whats(rwb))
    lessons = pwb["CAPYCOURSE LESSONS"]
    areas = [lessons.cell(1, c).value for c in range(2, 2 + 30 * 14, 14)]
    assert "Practice Tutor Maya" in areas                                        # her lessons in her own area
    reports = pwb["CAPY LESSON REPORTS"]
    assert any(re.search("Simple past|Numbers 1-100", str(reports.cell(r, 7).value)) for r in range(5, 30))
    exports = os.path.join(app.config["EXCEL_DIR"], "exports")
    assert [f for f in os.listdir(exports) if f.endswith(".xlsx")]              # the real copy is still there


def test_writing_over_a_shared_formula_keeps_its_group_working():
    """Found in Excel (27 Nov 2026): overwriting the cell that holds a shared formula made Excel refuse the file."""
    from capy.excel_export import Sheet, shared_orphans
    xml = ('<worksheet><sheetData>'
           '<row r="6"><c r="L6"><f t="shared" ref="L6:L8" si="0">IF(B6="","","Manual")</f><v></v></c></row>'
           '<row r="7"><c r="B7"><v>1</v></c><c r="L7"><f t="shared" si="0"/><v>Manual</v></c></row>'
           '<row r="8"><c r="L8" t="str"><f si="0" t="shared"/><v></v></c></row>'
           '</sheetData></worksheet>')
    sheet = Sheet(xml)
    sheet.set("L6", "App · Tutor", allow_formula=True)
    out = sheet.xml()
    assert shared_orphans(out) == 0 and 'App · Tutor' in out
    assert '<f>IF(B7="","","Manual")</f>' in out and '<f>IF(B8="","","Manual")</f>' in out
    assert '<c r="B7"><v>1</v></c>' in out                      # the cell before it is untouched

def test_the_bank_balances_come_first_with_each_month_end(admin, app):
    """0.13 (owner, 28 Nov 2026: "I cannot find the current balance of each bank account"): Overview starts with the
    current balances, Cash & accounts has the statement (starting balance + deposits − withdrawals) and the balance at
    the end of each month; the same in CAPY FINANCE part 1."""
    from test_excel_export import workbook
    import_bytes(admin, workbook())
    month = today()[:7]
    add(admin, "account", {**ACCOUNT, "opening_balance": "1.000.000", "opening_date": f"{month}-01"})
    add(admin, "account", {**ACCOUNT, "name": "Made-up Bank Two", "account_number": "456"})       # no starting balance
    add(admin, "expense", {"day": today(), "category": "Rent", "what": "Room", "amount": "100000",
                           "paid_from": ACCOUNT["name"], "note": ""})
    page = admin.get("/money").data.decode()
    top = page.index("Bank balances")
    assert top < page.index("Income statement") and top < page.index("Gross profit")     # first on the page
    assert "Total current balance" in page and "Rp 900,000" in page and "No starting balance yet" in page
    assert "1 account(s) have no starting balance yet" in page
    cash = admin.get("/money/cash").data.decode()
    assert "Total deposits" in cash and "Total withdrawals" in cash and "Current balance" in cash
    me = cash[cash.index("Balance at the end of each month"):]
    assert "Rp 900,000" in me and "(so far)" in me and "—" in me                  # earlier months: before the start
    wb = load_workbook(BytesIO(post(admin, "/data/excel").data))
    values = load_workbook(BytesIO(post(admin, "/data/excel").data), data_only=True)["CAPY FINANCE"]
    fin = wb["CAPY FINANCE"]
    labels = [fin.cell(i, 1).value for i in range(1, fin.max_row + 1)]
    assert labels.index("1 · ACCOUNT BALANCES (starting balance + total deposits − total withdrawals = current balance)") == 3
    total = labels.index("TOTAL CURRENT BALANCE IDR (all accounts)") + 1
    assert str(fin.cell(total, 9).value).startswith("=SUM(") and values.cell(total, 9).value == 900000
    head = next(i for i, v in enumerate(labels, 1) if str(v).startswith("Balance at the end of each month"))
    row = head + 1
    m = int(month[5:])
    assert str(fin.cell(row, m + 1).value).startswith("=IF(OR(") and values.cell(row, m + 1).value == 900000
    if m > 1:
        assert values.cell(row, m).value in ("", None)                          # before the starting date
