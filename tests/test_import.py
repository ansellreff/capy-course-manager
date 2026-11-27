"""Import from the CapyCourse Excel layout, with a small MADE-UP workbook built here (never the owner's file)."""
import re
from io import BytesIO

from openpyxl import Workbook

from conftest import post


def workbook() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "CAPYCOURSE SETUP"
    # Teachers A:J from row 6 (C is automatic: a value there must be ignored)
    ws["A6"], ws["B6"], ws["C6"], ws["D6"], ws["E6"], ws["F6"] = "Tina", "Kak Tina", "IGNORED", "Yes", "No", "BCA"
    ws["A7"], ws["D7"], ws["E7"] = "Rudi", "Yes", "Yes"
    ws["A8"], ws["D8"] = "Old", "No"
    # Teacher courses AQ:AR
    ws["AQ6"], ws["AR6"] = "Tina", "English"
    ws["AQ7"], ws["AR7"] = "Rudi", "Mandarin"
    # Students P:W, X is automatic
    ws["P6"], ws["Q6"], ws["R6"], ws["S6"], ws["X6"] = "Ayu", "Tina", "Private", 60000, 999
    ws["P7"], ws["Q7"], ws["R7"], ws["T7"], ws["U7"] = "Bayu", "Rudi", "Group", 0, "No"
    ws["P8"], ws["Q8"], ws["R8"] = "Citra", "Nobody", "Private"
    ws["P9"], ws["Q9"], ws["R9"], ws["S9"] = "Dian", "Tina", "Private", 400
    ws["P10"], ws["Q10"], ws["R10"] = "Ayu", "Rudi", "Group"          # the same person, a second course
    # Course rates AK:AN
    ws["AK6"], ws["AL6"], ws["AM6"], ws["AN6"] = "English", "Private", 50000, 5000
    ws["AK7"], ws["AL7"], ws["AM7"] = "Mandarin", "Group", 100000
    # Settings AC6-AC10, AC17
    ws["AC6"], ws["AC8"], ws["AC17"] = 5000, "CapyCourse", "NTD Account"
    # Lessons: area 1 (column B) = Tina; Dian's lessons paid into the NTD account
    ls = wb.create_sheet("CAPYCOURSE LESSONS")
    ls["B1"] = "Tina"
    ls["C6"], ls["H6"] = "Dian", "NTD Account"
    ls["C7"], ls["H7"] = "Dian", "NTD Account"
    ls["C8"], ls["H8"] = "Ayu", "BCA"
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def preview(admin):
    return post(admin, "/data/import", {"workbook": (BytesIO(workbook()), "copy.xlsx")},
                content_type="multipart/form-data")


def test_import_shows_a_preview_and_saves_nothing_yet(admin):
    page = preview(admin)
    assert page.status_code == 200
    assert b"Tina" in page.data and b"IGNORED" not in page.data
    assert b"Citra" in page.data and b"the tutor in Excel is not in the tutor list" in page.data
    assert b"Tina" not in admin.get("/tutors").data


def test_import_writes_only_typed_columns_and_follows_the_rules(admin):
    payload = re.search(rb'name="payload" value="([^"]+)"', preview(admin).data).group(1).decode()
    assert post(admin, "/data/import/save", {"payload": payload}).status_code == 302
    tutors = admin.get("/tutors").data
    assert b"Tina" in tutors and b"Rudi" in tutors and b"Old" in tutors
    from capy.db import get_db
    from capy.views import students_query
    from flask import g
    from capy.money import current_rate
    with admin.application.test_request_context():                        # one line per course, like the Excel
        g.rate = current_rate(get_db(), fetch=False)
        courses = {(s["name"], s["tutor_name"]): s["terms"] for s in students_query(get_db())}
    ayu = courses[("Ayu", "Tina")]
    assert (ayu["subject"], ayu["price"], ayu["admin_fee"], ayu["tutor_fee"]) == ("English", 60000, 5000, 55000)
    bayu = courses[("Bayu", "Rudi")]                                       # own admin fee 0: the whole group price
    assert (bayu["subject"], bayu["price"], bayu["admin_fee"], bayu["tutor_fee"]) == ("Mandarin", 100000, 0, 100000)
    assert 999 not in [v for t in courses.values() for v in t.values()]  # the automatic column X was not read
    assert ("Ayu", "Rudi") in courses                                    # Ayu's second course
    students = admin.get("/students").data
    ayu = re.search(rb'href="/students/(\d+)">Ayu', students).group(1).decode()
    page = admin.get(f"/students/{ayu}").data
    assert b"Tina" in page and b"Rudi" in page                           # one person, both courses
    dian = re.search(rb'href="/students/(\d+)">Dian', students).group(1).decode()
    assert b"NTD" in admin.get(f"/students/{dian}").data
    assert b"Before an Excel import" in admin.get("/data/").data


def test_importing_twice_changes_nothing_the_second_time(admin):
    for _ in range(2):
        payload = re.search(rb'name="payload" value="([^"]+)"', preview(admin).data).group(1).decode()
        post(admin, "/data/import/save", {"payload": payload})
    assert len(re.findall(rb'href="/students/\d+"', admin.get("/students").data)) == 4
    assert b"0 new" in preview(admin).data
