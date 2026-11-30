"""Version 0.17 (owner, 1 Dec 2026): ONE linked Excel file (in the OneDrive folder on this PC) is updated in place,
not a new copy each time: link → preview (made and checked on a copy) → update → undo. Here the "OneDrive file" is a
MADE-UP workbook in a temporary folder; never the owner's file."""
import os
import re

from openpyxl import load_workbook

from capy.db import get_db
from conftest import keep_csrf, post
from test_logs import edit_course
from test_tutor_pay import import_bytes
from test_workflow import workbook_with_workflow


def linked_file(admin, tmp_path, name="Capy Course Management Excel.xlsx"):
    """The made-up workbook imported into the app, and the same workbook as the linked 'OneDrive' file."""
    data = workbook_with_workflow()
    import_bytes(admin, data)
    folder = tmp_path / "OneDrive" / "Capy Course"
    folder.mkdir(parents=True)
    p = folder / name
    p.write_bytes(data)
    assert post(admin, "/data/linked/file", {"path": str(p)}).status_code == 302
    return p


def preview(admin):
    page = post(admin, "/data/linked/preview")
    assert page.status_code == 200, page.data[:300]
    payload = re.search(r'name="payload" value="([^"]+)"', page.data.decode()).group(1)
    return page.data.decode(), payload


def update(admin):
    _, payload = preview(admin)
    return post(admin, "/data/linked/save", {"payload": payload, "step": "save"})


def setup_value(p, ref):
    return load_workbook(p)["CAPYCOURSE SETUP"][ref].value


def last_update_id(app):
    with app.app_context():
        return get_db().value("SELECT id FROM change_log WHERE entity = 'linked_excel' AND action = 'updated' "
                              "ORDER BY id DESC LIMIT 1")


def test_linking_needs_an_existing_xlsx_and_writes_nothing(admin, app, tmp_path):
    for wrong, says in ((str(tmp_path / "nope.xlsx"), "not on this PC"), (str(tmp_path), "not an .xlsx")):
        r = post(admin, "/data/linked/file", {"path": wrong})
        assert says in admin.get(r.headers["Location"]).data.decode()
    p = linked_file(admin, tmp_path)
    before = p.read_bytes()
    page = admin.get("/data/").data.decode()
    assert 'id="linked"' in page and "Capy Course Management Excel.xlsx" in page and "Update Excel" in page
    assert p.read_bytes() == before                                   # linking never writes


def test_preview_changes_nothing_then_update_writes_the_apps_change_into_the_same_file(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    edit_course(admin, app, "Ayu", price="65000")                     # a change made in the app
    before = p.read_bytes()
    page, payload = preview(admin)
    assert "Not written yet" in page and "Ayu (Tina)" in page and "65,000" in page and "Check OK" in page
    assert p.read_bytes() == before                                   # the preview does not touch the file
    assert post(admin, "/data/linked/save", {"payload": payload, "step": "save"}).status_code == 302
    assert setup_value(p, "S6") == 65000                              # the same file now has the app's price
    assert sorted(os.listdir(p.parent)) == ["Capy Course Management Excel.xlsx"]     # no new file next to it
    assert "WORKFLOW_CHANGE NOTE" in load_workbook(p, read_only=True).sheetnames
    with app.app_context():
        assert get_db().one("SELECT file FROM export_log ORDER BY id DESC LIMIT 1")["file"].startswith("linked/")
    assert "Linked file" in admin.get("/data/").data.decode()        # the update is in the export log too


def test_undo_puts_the_file_back_as_it_was(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    edit_course(admin, app, "Ayu", price="65000")
    before = p.read_bytes()
    update(admin)
    assert p.read_bytes() != before
    r = post(admin, f"/undo/{last_update_id(app)}", {"back": "/data/"})
    assert r.status_code == 302 and p.read_bytes() == before


def test_undo_refuses_when_the_file_changed_after_the_update(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    update(admin)
    wb = load_workbook(p)
    wb["CAPYCOURSE SETUP"]["W6"] = "typed in Excel after the update"
    wb.save(p)                                                         # the owner worked in it meanwhile
    after_owner = p.read_bytes()
    r = post(admin, f"/undo/{last_update_id(app)}", {"back": "/data/"})
    assert "changed" in admin.get(r.headers["Location"]).data.decode().lower()
    assert p.read_bytes() == after_owner                               # the owner's work is not lost


def test_a_file_changed_after_the_preview_is_not_written(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    _, payload = preview(admin)
    os.utime(p, (1, 1))                                                # Excel / OneDrive saved it meanwhile
    kept = p.read_bytes()
    r = post(admin, "/data/linked/save", {"payload": payload, "step": "save"})
    assert "changed since the preview" in admin.get(r.headers["Location"]).data.decode()
    assert p.read_bytes() == kept and last_update_id(app) is None


def test_cancel_leaves_the_file_and_removes_the_work_copies(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    before = p.read_bytes()
    _, payload = preview(admin)
    work = os.path.join(app.config["EXCEL_DIR"], "linked")
    assert any(n.startswith("after_") for n in os.listdir(work))
    post(admin, "/data/linked/save", {"payload": payload, "step": "cancel"})
    assert p.read_bytes() == before
    assert not any(n.startswith(("after_", "before_")) for n in os.listdir(work))


def test_edits_typed_in_the_excel_are_shown_before_they_are_written_over(admin, app, tmp_path):
    p = linked_file(admin, tmp_path)
    wb = load_workbook(p)
    wb["CAPYCOURSE SETUP"]["S6"] = 99000                              # typed in Excel, not imported
    wb.save(p)
    page, _ = preview(admin)
    assert "edits typed in Excel that the app does not have" in page and "99,000" in page


def test_practice_data_never_goes_into_the_linked_file(admin, app, tmp_path):
    from test_practice import add_practice
    p = linked_file(admin, tmp_path)
    add_practice(app)
    update(admin)
    wb = load_workbook(p, read_only=True)
    names = {str(c) for row in wb["CAPYCOURSE SETUP"].iter_rows(min_row=6, max_row=60, max_col=1, values_only=True)
             for c in row if c}
    with app.app_context():
        practice = {r["name"] for r in get_db().all("SELECT name FROM users WHERE is_practice = 1")}
    assert practice and not (names & practice)


def test_the_path_stays_out_of_backups_and_only_the_admin_tutor_may(admin, client, app, tmp_path):
    p = linked_file(admin, tmp_path)
    backup = admin.get("/data/backup.json").data.decode()
    assert "linked_excel_path" not in backup                          # the setting itself
    assert str(p.parent).replace("\\", "\\\\") not in backup and str(p.parent) not in backup   # no folder of this PC
    post(admin, "/logout")
    keep_csrf(client)                                                  # signing out clears the form key
    for url in ("/data/linked/file", "/data/linked/preview", "/data/linked/save"):
        assert "/login" in post(client, url).headers["Location"]

