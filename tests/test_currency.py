"""Version 0.13 (owner, 28 Nov 2026): a student course's currency in Setup AA ("Currency of S and T"), a dropdown IDR /
NTD, written from the app and read back on import; RECORDS M / N and the slip follow it (an empty AA keeps the old
rule: the account paid into). MADE-UP data only."""
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy.db import get_db
from capy.excel_export import CURRENCY_HEAD, currency_formulas, follows_currency, sheet_paths
from conftest import post
from test_app import add
from test_excel_export import SETUP, import_it, workbook
from test_tutor_pay import import_bytes

S, R = "'CAPYCOURSE SETUP'!", "'CAPYCOURSE RECORDS'!"
RECORDS_RULE = (f"_xlpm.fx,IF(({R}$H$6:INDEX({R}$H$6:$H$10005,{S}$AC$12)={S}$AC$17)*({S}$AC$17&lt;&gt;\"\")*"
                f"ISNUMBER({S}$AC$16),{S}$AC$16,1),_xlpm.cl")
SLIP_RULE = (f"IF(IF(({R}$H$6:$H$10005={S}$AC$17)*({S}$AC$17&lt;&gt;\"\")*ISNUMBER({S}$AC$16),{S}$AC$16,1)&lt;&gt;1,"
             "\" (NTD)\",\"\")")


def course_of(app, name):
    with app.app_context():
        return get_db().one("SELECT s.* FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = ?", name)


def test_the_currency_column_is_written_with_its_dropdown(admin, app):
    import_it(admin)
    ayu = course_of(app, "Ayu")
    course = {k: ("" if ayu[k] is None else str(ayu[k])) for k in ("user_id", "tutor_id", "class_type", "price",
                                                                    "admin_fee", "status", "subject", "note")}
    add(admin, "course", {**course, "price": "400", "admin_fee": "30", "price_currency": "NTD"}, row_id=ayu["id"])
    data = post(admin, "/data/excel").data
    ws = load_workbook(BytesIO(data))[SETUP]
    assert ws["AA5"].value == CURRENCY_HEAD
    row = next(r for r in range(6, 20) if ws[f"P{r}"].value == "Ayu")
    assert ws[f"AA{row}"].value == "NTD" and ws[f"S{row}"].value == 400
    other = next(r for r in range(6, 20) if ws[f"P{r}"].value == "Bayu")
    assert ws[f"AA{other}"].value == "IDR"
    with zipfile.ZipFile(BytesIO(data)) as z:
        xml = z.read(sheet_paths(z)[SETUP]).decode()
    assert xml.count('sqref="AA6:AA505"') == 1 and '<formula1>"IDR,NTD"</formula1>' in xml


def test_the_currency_typed_in_the_excel_comes_back_and_an_empty_one_is_guessed(admin, app):
    wb = load_workbook(BytesIO(workbook()))
    wb[SETUP]["AA6"] = "NTD"                       # Ayu: typed in Excel with the dropdown; Bayu: empty
    out = BytesIO()
    wb.save(out)                                   # a made-up test copy only
    import_bytes(admin, out.getvalue())
    assert course_of(app, "Ayu")["price_currency"] == "NTD"
    assert course_of(app, "Bayu")["price_currency"] == "IDR"      # empty: from the lessons paid (none into NTD)
    page = admin.get(f"/students/{course_of(app, 'Ayu')['user_id']}").data.decode()
    assert "NTD" in page                                           # the web app shows the course's currency


def test_the_ntd_rule_follows_the_students_currency_once():
    xml = f"<f>LET({RECORDS_RULE},x)</f><f>LET({RECORDS_RULE.replace('fx', 'fy')},y)</f><f>{SLIP_RULE}</f>"
    new, n = currency_formulas(xml)
    assert n == 3 and follows_currency(new) == 3
    assert f"{S}$AA$6:$AA$505" in new and '_xlpm.cu="NTD",1,IF(_xlpm.cu="IDR",0,' in new
    assert f"({R}$H$6:$H$10005={S}$AC$17)" in new                 # an empty currency: the old rule
    assert currency_formulas(new) == (new, 0)                     # a copy of a copy: not twice
