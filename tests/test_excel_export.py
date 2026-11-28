"""The updated Excel copy and its check, with a small MADE-UP workbook in the CapyCourse layout (never the owner's)."""
import hashlib
import os
import re
import shutil
import zipfile
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

from capy.db import get_db
from capy.excel_export import LESSONS, SETUP, Sheet, export, sheet_paths, verify
from conftest import post
from test_app import add


def made_up_png(size=60, color=(30, 90, 160)) -> bytes:
    """A plain square picture (a made-up logo)."""
    from PIL import Image
    out = BytesIO()
    Image.new("RGB", (size, size), color).save(out, "PNG")
    return out.getvalue()


def workbook() -> bytes:
    wb = Workbook()
    wb.active.title = "YEAR"
    wb.active["B7"] = 2026
    ws = wb.create_sheet(SETUP)
    ws["A5"], ws["P5"] = "Teacher (short name, unique)", "Student"
    ws["A6"], ws["B6"], ws["D6"], ws["E6"], ws["F6"] = "Tina", "Kak Tina", "Yes", "No", "BCA"
    ws["C6"] = "=TEXTJOIN(\", \",TRUE,AR6:AR255)"                        # automatic: never written
    ws["A7"], ws["D7"], ws["E7"] = "Rudi", "Yes", "Yes"
    ws["AQ6"], ws["AR6"], ws["AQ7"], ws["AR7"] = "Tina", "English", "Rudi", "Mandarin"
    ws["P6"], ws["Q6"], ws["R6"], ws["S6"], ws["T6"], ws["U6"] = "Ayu", "Tina", "Private", 60000, 5000, "Yes"
    ws["X6"] = "=S6-T6"                                                   # automatic
    ws["P7"], ws["Q7"], ws["R7"], ws["U7"] = "Bayu", "Rudi", "Group", "Yes"
    ws["AK6"], ws["AL6"], ws["AM6"], ws["AN6"] = "English", "Private", 45000, 5000
    ws["AK7"], ws["AL7"], ws["AM7"], ws["AN7"] = "Mandarin", "Group", 100000, 5000
    ws["AC6"], ws["AC8"] = 5000, "CapyCourse"
    for sq, formula in (("U6:U505", '"Yes,No"'), ("D6:D55", '"Yes,No"'), ("R6:R505", '"Private,Group,Kids,Other"')):
        dv = DataValidation(type="list", formula1=formula)
        dv.add(sq)
        ws.add_data_validation(dv)
    ws["AC11"] = 2026                                                     # the year (a formula in the real file)
    ws["AB17"], ws["AC17"] = "NTD account for students' payments", ""
    for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")):
        ws[f"AH{6 + i}"] = m
    ls = wb.create_sheet(LESSONS)
    ls["B1"], ls["P1"] = "Tina", "Rudi"
    for row in range(6, 12):                                              # Entered by default formula (field 10)
        ls[f"L{row}"] = f'=IF(B{row}="","","Manual")'
    ls["B6"], ls["C6"], ls["I6"] = 46300, "Ayu", "typed by hand"          # an existing lesson row stays
    rs = wb.create_sheet("CAPYCOURSE RECORDS")
    rs["U5"], rs["V5"], rs["X5"] = "Teacher", "Month (Jan-Dec)", "Amount paid IDR"
    for row in range(6, 12):
        rs[f"AE{row}"] = f'=IF(U{row}="","","Manual")'
    rs["U6"], rs["V6"], rs["W6"], rs["X6"] = "Tina", "Oct", 46326, 55000  # an existing salary payment stays
    rs["AG6"], rs["AQ6"] = "Tina", 55000                                  # the Excel's own summary: Tina, Oct
    rs["AG7"] = "Rudi"
    sl = wb.create_sheet("CAPYCOURSE SLIP")                               # the slip, in its Indonesian words
    for ref, text in (("B2", "SLIP GAJI TUTOR"), ("B8", "Nama Tutor"), ("D8", "Periode"), ("B11", "Kursus"),
                      ("D11", "Status Pembayaran"), ("B14", "No"), ("C14", "Nama Kelas"), ("D14", "Jumlah Sesi"),
                      ("E14", "Fee per Sesi"), ("F14", "Total Fee"), ("C40", "Total Sesi"),
                      ("E40", "Total Pendapatan (Rp)"), ("E41", "Total Pendapatan (NTD)"), ("B42", "Nama Rekening"),
                      ("D42", "Bank"), ("F42", "Nomor Rekening"), ("E45", "Hormat kami,"), ("H3", "Tina"),
                      ("H6", "H3 = teacher, H4 = month")):
        sl[ref] = text
    sl["B4"] = '="REKAP FEE KURSUS"&IF(H3="",""," "&SUBSTITUTE(SUBSTITUTE(H3,"English","Inggris"),"Japanese","Jepang"))'
    sl["B5"] = '="No. Slip: CC-"&H3'
    sl["B9"] = '=IF(H3="","Pilih tutor di H3",H3)'
    sl["D9"] = '=IF(H3="","Pilih bulan di H4",CHOOSE(1,"Januari","Februari","Maret","April","Mei","Juni","Juli",' \
               '"Agustus","September","Oktober","November","Desember"))'
    sl["B12"] = '=IF(H3="","Beberapa kursus",SUBSTITUTE(SUBSTITUTE(H3,"English","Inggris"),"Japanese","Jepang"))'
    sl["D12"] = '=IF(H3="","Belum dibayar","LUNAS"&" ("&CHOOSE(1,"Jan","Mei","Agu","Okt","Des")&")")&' \
                '"Dibayar Rp "&" dari Rp "'
    sl["B15"] = '=IF(H3="","Belum ada kelas tercatat untuk bulan ini","Penyesuaian")'
    sl["B52"] = "='CAPYCOURSE SETUP'!$AC$9&\"\""
    dv = DataValidation(type="custom", formula1="FALSE")
    dv.add("B2:F52")
    sl.add_data_validation(dv)
    sl["D12"] = sl["D12"].value + "&F40"                                  # a cell pointing at the totals
    sl["D40"] = "=SUM(D15:D39)"
    sl.print_area = "B2:F52"
    from openpyxl.drawing.image import Image as SheetImage
    sl.add_image(SheetImage(BytesIO(made_up_png())), "F2")               # a made-up logo, top right
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def import_it(admin):
    page = post(admin, "/data/import", {"workbook": (BytesIO(workbook()), "copy.xlsx")},
                content_type="multipart/form-data")
    payload = re.search(rb'name="payload" value="([^"]+)"', page.data).group(1).decode()
    post(admin, "/data/import/save", {"payload": payload})


def report_a_lesson(admin, app):
    with app.app_context():
        db = get_db()
        cid = db.value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = 'Ayu'")
    add(admin, "slot", {"student_id": str(cid), "weekday": "0", "start_time": "16:00", "minutes": "60", "tz": "+7",
                        "active": "1"})
    with app.app_context():
        lid = get_db().value("SELECT id FROM lessons WHERE student_id = ? ORDER BY start_utc LIMIT 1", cid)
    add(admin, "report", {"attendance": "present", "sessions": "2", "topic": "x"}, row_id=lid)
    return cid, lid


def sha(path) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def test_the_updated_copy_writes_typed_columns_only_and_keeps_the_dropdowns(admin, app, tmp_path):
    import_it(admin)
    cid, lid = report_a_lesson(admin, app)
    source = os.path.join(app.config["EXCEL_DIR"], "source", os.listdir(os.path.join(app.config["EXCEL_DIR"],
                                                                                       "source"))[0])
    before = sha(source)
    r = post(admin, "/data/excel")
    assert r.status_code == 200 and r.headers["Content-Disposition"].startswith("attachment")
    assert sha(source) == before                                           # the source is never changed
    out = tmp_path / "copy.xlsx"
    out.write_bytes(r.data)
    wb = load_workbook(out, data_only=False)
    ls, ws = wb[LESSONS], wb[SETUP]
    assert ls["I6"].value == "typed by hand"                               # the existing row stays
    assert ls["B7"].value is not None and ls["C7"].value == "Ayu" and ls["E7"].value == 2
    assert ls["I7"].value == f"App #{lid}" and ls["L7"].value == "App · Tina"
    assert str(ls["L8"].value).startswith("=IF(")                          # the next default formula stays
    assert ws["C6"].value.startswith("=TEXTJOIN") and ws["X6"].value == "=S6-T6"
    with zipfile.ZipFile(out) as z, zipfile.ZipFile(source) as s:
        setup_xml = z.read(sheet_paths(z)[SETUP]).decode()
        assert setup_xml.count("<dataValidation ") == s.read(sheet_paths(s)[SETUP]).decode().count("<dataValidation ") + 1
        assert 'sqref="AA6:AA505"><formula1>"IDR,NTD"</formula1>' in setup_xml           # 0.13: the currency
        assert '"Yes,No,Break"' in setup_xml                               # E1
        year = sheet_paths(s)["YEAR"]
        assert z.read(year) == s.read(year)                                # other sheets byte for byte


def test_only_the_newest_copy_stays(admin, app):
    import_it(admin)
    exports = os.path.join(app.config["EXCEL_DIR"], "exports")
    os.makedirs(exports, exist_ok=True)
    with open(os.path.join(exports, "capycourse_export_2026-01-01_0000.xlsx"), "wb") as f:     # an older copy
        f.write(b"old")
    with open(os.path.join(exports, "my own notes.txt"), "w") as f:                          # not a copy: stays
        f.write("x")
    assert post(admin, "/data/excel").status_code == 200
    assert post(admin, "/data/excel").status_code == 200
    names = sorted(os.listdir(exports))
    assert len([n for n in names if n.startswith("capycourse_export_")]) == 1 and "my own notes.txt" in names


def test_a_lesson_is_never_written_twice_and_on_break_reaches_excel(admin, app, tmp_path):
    import_it(admin)
    cid, lid = report_a_lesson(admin, app)
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, os.listdir(src_dir)[0])
        first = str(tmp_path / "first.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []
        db.run("UPDATE students SET status = 'break' WHERE id = ?", cid)
        db.commit()
        second = str(tmp_path / "second.xlsx")
        export(db, first, second)                                          # an earlier copy as the source
        assert verify(db, second, first) == []
    ls = load_workbook(second)[LESSONS]
    notes = [ls[f"I{r}"].value for r in range(6, 20)]
    assert notes.count(f"App #{lid}") == 1
    assert load_workbook(second)[SETUP]["U6"].value == "Break"


def test_a_payment_reaches_the_copy_later_on_the_same_row(admin, app, tmp_path):
    import_it(admin)
    cid, lid = report_a_lesson(admin, app)
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, os.listdir(src_dir)[0])
        first = str(tmp_path / "first.xlsx")
        export(db, source, first)                                         # not paid yet: no Received
    assert load_workbook(first)[LESSONS]["M7"].value is None
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": ""}, row_id=lid)
    with app.app_context():
        db = get_db()
        second = str(tmp_path / "second.xlsx")
        report = export(db, first, second)
        assert report["lessons_added"] == 0 and report["lessons_updated"] == 1
        assert verify(db, second, first) == []
    ls = load_workbook(second)[LESSONS]
    assert ls["M7"].value == "✓" and ls["N7"].value is not None and ls["I7"].value == f"App #{lid}"


def test_the_check_finds_a_wrong_cell(admin, app, tmp_path):
    import_it(admin)
    report_a_lesson(admin, app)
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, os.listdir(src_dir)[0])
        good = str(tmp_path / "good.xlsx")
        export(db, source, good)
        bad = str(tmp_path / "bad.xlsx")
        shutil.copy(good, bad)
        with zipfile.ZipFile(good) as z:                                    # change one typed cell inside
            path = sheet_paths(z)[SETUP]
            sheet = Sheet(z.read(path).decode())
            sheet.set("S6", 99999)
            with zipfile.ZipFile(bad, "w") as zb:
                for info in z.infolist():
                    zb.writestr(info, sheet.xml().encode() if info.filename == path else z.read(info.filename))
        problems = verify(db, bad, source)
    assert any("S6" in p for p in problems)
