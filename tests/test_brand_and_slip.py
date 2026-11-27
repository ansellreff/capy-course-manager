"""Version 0.6 (the owner's review of milestone 4): the month chooser, a salary payment only after the month's
review, the brand (logo, names, colour), the slip designer and the Excel copy's slip following it. MADE-UP data."""
import os
import re
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy.db import get_db
from capy.excel_export import SLIP, export, sheet_paths, verify
from conftest import post
from test_app import add
from test_excel_export import made_up_png, workbook
from test_tutor_pay import a_lesson, import_bytes, today


def layout(**changes) -> dict:
    """The slip designer's form: the starting layout with some changes."""
    v = {"slip_order": "header,tutor,course,table,bank,sign,footer", "slip_logo": "right", "slip_logo_size": "m",
         "slip_title_id": "SLIP GAJI TUTOR", "slip_title_en": "TUTOR SALARY SLIP"}
    for p in ("school", "tagline", "contact", "courses", "number", "tutor", "course", "bank", "sign", "footer"):
        v[f"slip_show_{p}"] = "1"
    v.update(changes)
    return {k: x for k, x in v.items() if x is not None}


# ---------------------------------------------------------------- 1. choosing a month

def test_the_month_chooser_jumps_to_any_month(admin):
    tid, *_ = a_lesson(admin)
    month = today()[:7]
    page = admin.get("/tutor-pay").data.decode()
    assert 'class="month-picker"' in page and "/tutor-pay?month=2026-01" in page      # every month of the year
    assert "mark-left" in page                                                        # a month with salary to pay
    page = admin.get(f"/tutor-pay/{tid}/{month}").data.decode()
    assert f"/tutor-pay/{tid}/2026-03" in page
    assert 'class="month-picker"' in admin.get("/schedule").data.decode()
    assert "/schedule?week=2026-03-01" in admin.get("/schedule").data.decode()


# ---------------------------------------------------------------- 2. no salary payment without the review

def test_a_salary_payment_comes_only_after_the_months_review(admin, app):
    tid, *_ = a_lesson(admin)
    month = today()[:7]
    overview = admin.get(f"/tutor-pay?month={month}").data.decode()
    assert "/edit/salary/new" not in overview                                   # no direct button any more
    assert f"/tutor-pay/{tid}/{month}#pay" in overview                           # Check and pay
    r = admin.get("/edit/salary/new")
    assert r.status_code == 302 and r.headers["Location"].endswith("/tutor-pay")
    month_page = admin.get(f"/tutor-pay/{tid}/{month}").data.decode()
    assert 'id="pay"' in month_page and "student not paid" in month_page        # the lesson isn't paid yet
    form = admin.get(f"/edit/salary/new?tutor={tid}&month={month}").data.decode()
    assert "review-box" in form and 'class="fixed-value"' in form               # the month's review, fixed tutor
    assert '<select id="f-tutor_id"' not in form and "1 student(s) still have 1 lesson(s) not paid" in form
    preview = post(admin, "/edit/salary/new", {"tutor_id": str(tid), "month": month, "paid_on": today(),
                                               "amount": "90000", "paid_from": "", "note": "", "step": "preview"})
    assert b"more than still to pay" in preview.data                            # 90,000 > 40,000: a warning


def test_accepting_a_proof_needs_the_account_and_removing_an_account_asks_first(admin, app):
    add(admin, "account", {"name": "Made-up Account", "bank": "BCA", "account_number": "1", "holder": "X",
                           "currency": "IDR", "show_students": "1", "note": ""})
    assert "data-confirm=" in admin.get("/settings").data.decode()              # Remove asks first
    r = post(admin, "/payments/999/confirm", {"paid_into": ""}, follow_redirects=True)   # no silent first account
    assert b"Choose the account the money came into" in r.data


# ---------------------------------------------------------------- 3. the brand

def test_the_logo_is_checked_shrunk_shown_everywhere_and_can_be_undone(admin, client, app):
    assert admin.get("/settings/logo").status_code == 200
    bad = post(admin, "/settings/logo", {"logo": (BytesIO(b"not a picture"), "x.png")},
               content_type="multipart/form-data", follow_redirects=True)
    assert b"not a picture that can be read" in bad.data
    post(admin, "/settings/logo", {"logo": (BytesIO(made_up_png(900)), "logo.png")},
         content_type="multipart/form-data")
    with app.app_context():
        db = get_db()
        img = db.one("SELECT id, width, height FROM images")
        assert img["width"] == 512 and img["height"] == 512                      # made smaller
    page = admin.get("/settings").data.decode()
    assert f"/brand/logo/{img['id']}" in page and 'class="brand-logo"' in page    # top of the page, favicon
    r = admin.get(f"/brand/logo/{img['id']}")
    assert r.status_code == 200 and r.mimetype == "image/jpeg" and "immutable" in r.headers["Cache-Control"]
    log_id = int(re.search(r"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}")
    assert 'class="brand-logo"' not in admin.get("/settings").data.decode()      # back to no logo


def test_the_brand_names_and_colour_show_on_every_page(admin, client):
    add(admin, "brand", {"school_name": "Kursus Contoh", "app_name": "Contoh Manager", "tagline": "Belajar seru",
                         "contact_line": "Jl. Contoh 1", "brand_color": "purple"}, row_id=1)
    page = admin.get("/").data.decode()
    assert 'data-brand="purple"' in page and "Contoh Manager" in page and "· Contoh Manager</title>" in page
    bad = post(admin, "/edit/brand/1", {"school_name": "X", "app_name": "Y", "brand_color": "gold",
                                        "step": "preview"})
    assert b"has-error" in bad.data                                              # only the checked colours


# ---------------------------------------------------------------- 4. the slip: Excel's look, the designer

def test_the_slip_looks_like_the_excel_slip_and_follows_the_layout(admin):
    tid, *_ = a_lesson(admin)
    month = today()[:7]
    slip = admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=id").data.decode()
    assert slip.count('class="slip-empty"') == 24                                # 25 lines, like the Excel
    assert slip.index('data-block="tutor"') < slip.index('data-block="table"') < slip.index('data-block="bank"')
    designer = admin.get("/edit/slip_layout/1").data.decode()
    assert "data-sortable" in designer and "Sample Tutor" in designer and "Tutor Contoh" in designer
    moved = post(admin, "/edit/slip_layout/1", {**layout(), "move": "bank:up"})  # without JavaScript: ↑
    assert b'value="header,tutor,course,bank,table,sign,footer"' in moved.data
    new = layout(slip_order="header,table,tutor,course,bank,sign,footer", slip_show_footer=None,
                 slip_title_en="SALARY SLIP", slip_logo="left", slip_color="1")
    preview = post(admin, "/edit/slip_layout/1", {**new, "step": "preview"}).data.decode()
    assert "Top of the slip → Classes and totals → Tutor and period" in preview and "slip-sample" in preview
    add(admin, "slip_layout", new, row_id=1)
    slip = admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=en").data.decode()
    assert slip.index('data-block="table"') < slip.index('data-block="tutor"')
    assert 'data-block="footer"' not in slip and "SALARY SLIP" in slip and "slip-brand" in slip
    assert "logo-left" in slip


def test_the_excel_copy_follows_the_slip_layout_logo_and_colour(admin, app, tmp_path):
    import_bytes(admin, workbook())                                              # also the Excel slip's logo
    with app.app_context():
        assert get_db().value("SELECT source FROM images") == "excel"
    add(admin, "brand", {"school_name": "CapyCourse", "app_name": "Capy Course", "tagline": "Made-up tagline",
                         "contact_line": "", "brand_color": "teal"}, row_id=1)
    new = layout(slip_order="header,tutor,course,bank,table,sign,footer", slip_show_sign=None,
                 slip_title_id="SLIP GAJI", slip_logo="left", slip_logo_size="l", slip_color="1")
    add(admin, "slip_layout", new, row_id=1)
    post(admin, "/settings/logo", {"logo": (BytesIO(made_up_png(80, (200, 40, 40))), "new.png")},
         content_type="multipart/form-data")
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first = str(tmp_path / "first.xlsx")
        report = export(db, source, first)
        assert report["slip_logo"] == "app logo"
        assert verify(db, first, source) == []
        # another layout on a copy of the copy: arranged again from the copy's own rows
        add(admin, "slip_layout", layout(slip_show_tagline="1", slip_logo="off"), row_id=1)
        second = str(tmp_path / "second.xlsx")
        export(db, first, second)
        assert verify(db, second, first) == []
    wb = load_workbook(first)
    sl, setup = wb[SLIP], wb["CAPYCOURSE SETUP"]
    assert setup["AC19"].value == "SLIP GAJI" and setup["AC21"].value == "Made-up tagline"
    assert setup["AB21"].value == "Tagline"
    assert "$AC$19" in sl["B2"].value and "$AC$21" in sl["B4"].value             # title, then the tagline line
    rows = {r: sl[f"B{r}"].value for r in range(2, 60)}
    bank = next(r for r, v in rows.items() if v == '=IF($H$7="English","Account holder","Nama Rekening")')
    table = next(r for r, v in rows.items() if v and "Belum ada kelas" in str(v))
    assert bank < table                                                          # the bank account moved up
    assert sl["H3"].value == "Tina" and sl["H7"].value == "Bahasa Indonesia"     # the choices stay in column H
    total = next(r for r in range(2, 60) if str(sl[f"D{r}"].value).startswith("=SUM(D"))
    assert sl[f"D{total}"].value == f"=SUM(D{table}:D{table + 24})"              # formulas follow their cells
    assert any(str(sl[f"D{r}"].value).endswith(f"&F{total}") for r in range(2, 60))
    sign = next(r for r, v in rows.items() if v is None and sl[f"E{r}"].value and "Hormat" in str(sl[f"E{r}"].value))
    assert sl.row_dimensions[sign].hidden                                        # the hidden signature
    with zipfile.ZipFile(first) as z:
        names = z.namelist()
        assert any(n.startswith("xl/media/capy_app_logo") for n in names)
        wbxml = z.read("xl/workbook.xml").decode()
        assert "'CAPYCOURSE SLIP'!$B$2:$F$" in wbxml
        drawing = next(z.read(n).decode() for n in names if n.startswith("xl/drawings/drawing") and n.endswith(".xml"))
        assert "<col>1</col>" in drawing and "<row>1</row>" in drawing           # the logo on the left, title row
        assert "FF0F6B64" in z.read("xl/styles.xml").decode()                    # the brand colour (teal)
    with zipfile.ZipFile(second) as z:
        drawing = next(z.read(n).decode() for n in z.namelist()
                       if n.startswith("xl/drawings/drawing") and n.endswith(".xml"))
        assert 'hidden="1"' in drawing                                           # "no logo"
        sheet = z.read(sheet_paths(z)[SLIP]).decode()
        assert sheet.count('hidden="1"') == 1                                    # only the empty contact line


def test_the_check_finds_a_slip_out_of_order(admin, app, tmp_path):
    import_bytes(admin, workbook())
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        good = str(tmp_path / "good.xlsx")
        export(db, source, good)
    add(admin, "slip_layout", layout(slip_order="header,table,tutor,course,bank,sign,footer"), row_id=1)
    with app.app_context():
        problems = verify(get_db(), good, source)                                # the copy is from before
    assert any("order of the app's slip layout" in p for p in problems)
