"""Milestone 8 (version 0.10), part 1: operating expenses and net income (Money → Expenses), the categories, and
all of it in the one updated Excel copy (CAPY EXPENSES, CAPY FINANCE part 8). MADE-UP data only."""
import os
import re
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy.db import get_db
from conftest import post
from test_app import add, sign_in_with_code
from test_money_overview import numbers
from test_tutor_pay import a_lesson, today


def expense(**values) -> dict:
    return {"day": today(), "category": "Rent", "what": "Room rent", "amount": "100000", "paid_from": "",
            "note": "", **values}


def expense_id(app, what: str) -> int:
    with app.app_context():
        return get_db().value("SELECT id FROM expenses WHERE what = ? ORDER BY id DESC LIMIT 1", what)


def test_an_expense_is_added_changed_removed_and_comes_back_with_undo(admin, app):
    tid, pid, cid, lid = a_lesson(admin)                        # kept this month: Rp 5,000
    month = today()[:7]
    r = add(admin, "expense", expense())
    assert r.headers["Location"].endswith(f"/money/expenses?period={month}")
    page = admin.get(f"/money/expenses?period={month}").data.decode()
    assert "Room rent" in page and "Rp 100,000" in page and "Rp -95,000" in page       # net = 5,000 - 100,000
    month_page = admin.get(f"/money?period={month}").data.decode()
    assert numbers(month_page, "Operating expenses") == "Rp 100,000" and numbers(month_page, "Net income") == "Rp -95,000"
    year = admin.get(f"/money?period={month[:4]}").data.decode()
    assert "Net income" in year and "Operating expenses" in year
    assert "Room rent" in admin.get(f"/money/expenses?period={month[:4]}").data.decode()     # the year too
    eid = expense_id(app, "Room rent")
    add(admin, "expense", expense(amount="150000"), row_id=eid)
    assert "Rp 150,000" in admin.get(f"/money/expenses?period={month}").data.decode()
    r = post(admin, f"/remove/expense/{eid}", follow_redirects=True)
    assert b"Room rent" in r.data and b"removed" in r.data and b"No expenses this month." in r.data
    log_id = int(re.search(rb"/undo/(\d+)", r.data).group(1))
    post(admin, f"/undo/{log_id}")
    assert "Room rent" in admin.get(f"/money/expenses?period={month}").data.decode()


def test_an_expense_paid_from_an_ntd_account_counts_in_rupiah(admin, app):
    add(admin, "account", {"name": "Taiwan account", "bank": "Made-up Bank", "account_number": "123",
                           "holder": "Made Up", "currency": "NTD", "show_students": "1", "note": ""})
    page = post(admin, "/edit/expense/new", {**expense(what="Books", amount="500", paid_from="Taiwan account",
                                                       category="Teaching materials"), "step": "preview"})
    assert b"This account is in NTD" in page.data
    add(admin, "expense", expense(what="Books", amount="500", paid_from="Taiwan account", category="Teaching materials"))
    with app.app_context():
        from capy.expenses import rows
        from capy.money import current_rate
        db = get_db()
        rate = current_rate(db, fetch=False)["idr_per_ntd"]
        found = rows(db, today()[:7], rate)
    assert found[0]["currency"] == "NTD" and found[0]["idr"] == round(500 * rate)


def test_an_expense_needs_an_amount_and_only_the_admin_tutor_sees_expenses(admin, client):
    page = post(admin, "/edit/expense/new", {**expense(amount="0"), "step": "preview"})
    assert b"Type an amount above 0." in page.data
    tid, *_ = a_lesson(admin)
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    assert client.get("/money/expenses").status_code == 403
    assert client.get("/edit/expense/new").status_code == 403
    assert post(client, "/remove/expense/1").status_code in (403, 404)


def test_categories_are_a_list_and_a_new_name_follows_its_expenses(admin, app):
    page = admin.get("/settings").data.decode()
    assert "Expense categories" in page and "Internet &amp; phone" in page
    add(admin, "expense", expense())
    with app.app_context():
        cat = get_db().value("SELECT id FROM expense_categories WHERE name = 'Rent'")
    add(admin, "expense_category", {"name": "Room rent and power"}, row_id=cat)
    with app.app_context():
        assert get_db().value("SELECT category FROM expenses") == "Room rent and power"
    page = post(admin, "/edit/expense_category/new", {"name": "marketing", "step": "preview"})
    assert b"already in the list" in page.data
    r = post(admin, f"/remove/expense_category/{cat}", follow_redirects=True)
    assert b"Room rent and power removed" in r.data


def test_expenses_and_net_income_reach_the_one_excel_copy_and_come_back(admin, app, tmp_path):
    from capy.excel_export import export, verify
    from test_excel_export import workbook
    from test_tutor_pay import import_bytes
    import_bytes(admin, workbook())
    add(admin, "expense", expense(what="Printer paper", category="Teaching materials", amount="75000"))
    r = post(admin, "/data/excel")
    wb = load_workbook(BytesIO(r.data))
    assert wb.sheetnames.count("CAPY EXPENSES") == 1
    ex = wb["CAPY EXPENSES"]
    assert [ex.cell(4, c).value for c in range(1, 9)] == ["Date", "Category", "What for", "Amount", "Paid from",
                                                           "Note", "Amount IDR", "Entered by"]
    assert ex["B5"].value == "Teaching materials" and ex["C5"].value == "Printer paper" and ex["D5"].value == 75000
    assert ex["H5"].value.startswith("App · ") and "expense #" in ex["H5"].value
    assert str(ex["G5"].value).startswith("=IF(") and ex.freeze_panes == "A5"
    assert ex["J5"].value == "Rent"                                 # the categories list for the dropdown
    assert any("B5:B504" in str(v.sqref) for v in ex.data_validations.dataValidation)
    money = wb["CAPY FINANCE"]
    labels = [money.cell(i, 1).value for i in range(1, money.max_row + 1)]
    assert "6 · OPERATING EXPENSES BY CATEGORY (CAPY EXPENSES)" in labels
    net_row = labels.index("Net income IDR (gross profit − operating expenses)") + 1
    assert "Teaching materials" in labels                               # part 6, per category
    assert str(money.cell(net_row, 2).value).startswith("=")         # a formula: kept − expenses
    account_head = labels.index("Account") + 1                        # part 1: the account balances
    assert money.cell(account_head, 9).value == "Current balance IDR"
    assert money.cell(account_head, 3).value.startswith("Starting balance")
    assert labels.index("1 · ACCOUNT BALANCES (starting balance + total deposits − total withdrawals = current balance)") == 3
    setup = wb["CAPYCOURSE SETUP"]
    assert setup["AB26"].value == "Healthy hours per week" and setup["AC26"].value == 30
    with app.app_context():                                         # the check, and a copy of a copy
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        export(db, first, second)
        assert verify(db, second, first) == []
    with zipfile.ZipFile(second) as z:
        assert z.read("xl/workbook.xml").decode().count('name="CAPY EXPENSES"') == 1
    # an expense typed in the Excel comes into the app on import, once (a second import adds nothing)
    typed = load_workbook(second)
    ws = typed["CAPY EXPENSES"]
    ws["A6"], ws["B6"], ws["C6"], ws["D6"] = typed["CAPY EXPENSES"]["A5"].value, "Printing", "Flyers", 40000
    out = BytesIO()
    typed.save(out)                                                 # a made-up test copy only
    page = import_bytes(admin, out.getvalue())
    assert b"Operating expenses" in page.data
    import_bytes(admin, out.getvalue())
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM expenses WHERE what = 'Flyers' AND source = 'excel'") == 1
        assert db.value("SELECT COUNT(*) FROM expense_categories WHERE name = 'Printing'") == 1
        assert db.value("SELECT COUNT(*) FROM expenses WHERE what = 'Printer paper'") == 1
