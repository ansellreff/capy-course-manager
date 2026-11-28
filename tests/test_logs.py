"""Version 0.14 (owner, 28 Nov 2026): the import note (what an import changes, item by item), the export note (what
changed since the previous export, also in the copy's sheet WORKFLOW_CHANGE NOTE), and the export / import logs
(every file kept until the owner deletes it, one at a time after a confirm page). MADE-UP data only."""
import os
import re
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy.change_notes import diff, line
from capy.db import get_db
from capy.excel_export import sheet_paths
from conftest import post
from test_app import add
from test_tutor_pay import import_bytes
from test_workflow import workbook_with_workflow


def course_of(app, name):
    with app.app_context():
        return get_db().one("SELECT s.* FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = ?", name)


def edit_course(admin, app, name, **changes):
    c = course_of(app, name)
    values = {k: ("" if c[k] is None else str(c[k])) for k in ("user_id", "tutor_id", "class_type", "price",
                                                                "admin_fee", "status", "subject", "note",
                                                                "price_currency")}
    add(admin, "course", {**values, **changes}, row_id=c["id"])


def test_diff_lists_new_changed_and_removed_items():
    old = {"Students and courses": {"Ayu (Tina)": {"price": 60000, "note": None}, "Old (Tina)": {"price": 1}}}
    new = {"Students and courses": {"Ayu (Tina)": {"price": 65000.0, "note": None}, "New (Tina)": {"price": 2}}}
    entries = diff(old, new)
    kinds = {(e["kind"], e["item"]) for e in entries}
    assert kinds == {("changed", "Ayu (Tina)"), ("added", "New (Tina)"), ("removed", "Old (Tina)")}
    changed = next(e for e in entries if e["kind"] == "changed")
    assert changed["changes"] == [["price", 60000, 65000]]                 # 65000.0 shown as 65,000, no .0
    assert line(changed) == "Changed · Students and courses · Ayu (Tina): Price per session 60,000 → 65,000"
    assert diff(old, new, removed=set()) and all(e["kind"] != "removed" for e in diff(old, new, removed=set()))


def test_the_import_note_shows_each_difference_and_is_kept_in_the_import_log(admin, app):
    import_bytes(admin, workbook_with_workflow())                       # the first import
    wb = load_workbook(BytesIO(workbook_with_workflow()))
    ws = wb["CAPYCOURSE SETUP"]
    ws["S6"] = 70000                                                    # Ayu's price changed in the Excel
    ws["P8"], ws["Q8"], ws["R8"], ws["U8"] = "Citra", "Tina", "Private", "Yes"     # a new student
    out = BytesIO()
    wb.save(out)                                                        # a made-up test copy only
    page = post(admin, "/data/import", {"workbook": (BytesIO(out.getvalue()), "copy.xlsx")},
                content_type="multipart/form-data").data.decode()
    assert "Import note: what this import changes in the app" in page
    assert "Ayu (Tina)" in page and "60,000" in page and "70,000" in page and "Citra (Tina)" in page
    payload = re.search(r'name="payload" value="([^"]+)"', page).group(1)
    r = post(admin, "/data/import/save", {"payload": payload})
    assert re.search(r"/data/imports/\d+$", r.headers["Location"])      # straight to the saved import note
    note = admin.get(r.headers["Location"]).data.decode()
    assert "Citra (Tina)" in note and "70,000" in note
    data = admin.get("/data/").data.decode()
    assert "Import log" in data and data.count("/data/imports/") >= 2   # both imports are in the log
    with app.app_context():
        files = [r["file"] for r in get_db().all("SELECT file FROM import_log")]
    assert len(files) == 2 and len(set(files)) == 2                     # each import kept as its own file


def test_the_export_note_compares_with_the_previous_export_in_the_sheet_and_the_log(admin, app):
    import_bytes(admin, workbook_with_workflow())
    first = post(admin, "/data/excel")
    assert first.status_code == 200
    with zipfile.ZipFile(BytesIO(first.data)) as z:
        wb = z.read("xl/workbook.xml").decode()
        assert 'name="WORKFLOW_CHANGE NOTE"' in wb and 'name="WORKFLOW"' not in wb
        xml = z.read(sheet_paths(z)["WORKFLOW_CHANGE NOTE"]).decode()
    assert "CATATAN PERUBAHAN (CHANGE NOTE)" in xml and "ekspor pertama" in xml
    edit_course(admin, app, "Ayu", price="65000")
    second = post(admin, "/data/excel")
    ws = load_workbook(BytesIO(second.data))["WORKFLOW_CHANGE NOTE"]
    texts = [str(ws.cell(r, 3).value) for r in range(1, ws.max_row + 1) if ws.cell(r, 3).value]
    assert any("dibandingkan dengan ekspor #" in t for t in texts)
    assert any(t.startswith("Changed · Students and courses · Ayu (Tina)") and "65,000" in t for t in texts)
    with app.app_context():
        rows = get_db().all("SELECT * FROM export_log ORDER BY id")
    assert len(rows) == 2 and rows[1]["previous_id"] == rows[0]["id"]
    page = admin.get(f"/data/exports/{rows[1]['id']}").data.decode()
    assert "Export note: what changed since the previous export" in page and "Ayu (Tina)" in page
    exports = os.path.join(app.config["EXCEL_DIR"], "exports")
    assert len([n for n in os.listdir(exports) if n.startswith("capycourse_export_")]) == 2     # both kept


def test_a_logged_file_is_deleted_only_after_the_confirm_page(admin, app):
    import_bytes(admin, workbook_with_workflow())
    post(admin, "/data/excel")
    post(admin, "/data/excel")
    with app.app_context():
        first = get_db().one("SELECT * FROM export_log ORDER BY id LIMIT 1")
    path = os.path.join(app.config["EXCEL_DIR"], first["file"])
    confirm = post(admin, f"/data/exports/{first['id']}/delete")
    assert confirm.status_code == 200 and b"Delete this file?" in confirm.data and os.path.exists(path)
    r = post(admin, f"/data/exports/{first['id']}/delete", {"confirm": "yes"})
    assert r.status_code == 302 and not os.path.exists(path)
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM export_log") == 1                      # only that one
        assert db.value("SELECT COUNT(*) FROM change_log WHERE entity = 'export_file' AND action = 'deleted'") == 1
    assert b"capycourse_export_" in admin.get("/data/").data                          # the other one stays


def test_the_imported_workbook_in_use_warns_before_it_is_deleted(admin, app):
    import_bytes(admin, workbook_with_workflow())
    with app.app_context():
        iid = get_db().value("SELECT id FROM import_log ORDER BY id DESC LIMIT 1")
    page = post(admin, f"/data/imports/{iid}/delete").data.decode()
    assert "the next updated copies are made from" in page
    download = admin.get(f"/data/imports/{iid}/download")
    assert download.status_code == 200 and download.headers["Content-Disposition"].startswith("attachment")


def test_files_made_before_the_log_are_listed_so_they_can_be_deleted(admin, app):
    exports = os.path.join(app.config["EXCEL_DIR"], "exports")
    os.makedirs(exports, exist_ok=True)
    with open(os.path.join(exports, "capycourse_export_2026-01-01_0000.xlsx"), "wb") as f:
        f.write(b"old")
    with open(os.path.join(exports, "my own notes.txt"), "w") as f:          # not a copy: not listed, never touched
        f.write("x")
    page = admin.get("/data/").data.decode()
    assert "capycourse_export_2026-01-01_0000.xlsx" in page and "made before the log" in page
    assert "my own notes.txt" not in page
