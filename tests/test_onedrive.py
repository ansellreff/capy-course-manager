"""Version 0.17 (owner, 2 Dec 2026): the Excel file in the owner's shared OneDrive folder, kept up to date by itself.
A FAKE OneDrive (capy.onedrive.http replaced): no internet, no Microsoft account. MADE-UP data only."""
import json
import re
from io import BytesIO
from urllib.parse import parse_qs

import pytest
from openpyxl import load_workbook

from capy import onedrive as od
from capy import onedrive_sync as sync
from capy.backup import snapshot
from capy.db import get_db
from conftest import post
from test_app import add
from test_excel_export import SETUP, workbook

LINK = "https://1drv.ms/f/c/0000made0up/FOLDER-made-up"


class FakeOneDrive:
    """One folder with one made-up workbook; every save gets a new eTag / cTag, like OneDrive."""

    def __init__(self):
        self.content = workbook()
        self.version = 1
        self.by = "Owner"
        self.uploads = 0
        self.refuse_token = False
        self.change_before_upload = False
        self.locked = False                                   # open for editing somewhere: uploads refused (423)
        self.downloads = 0

    def edit_in_excel(self, who="Tutor Two (made-up)", cells=None):
        wb = load_workbook(BytesIO(self.content))
        for ref, value in (cells or {f"{SETUP}!AC8": "Edited in Excel (made-up)"}).items():
            sheet, cell = ref.split("!")
            wb[sheet][cell] = value
        out = BytesIO()
        wb.save(out)                                            # a made-up test workbook only
        self.content, self.version, self.by = out.getvalue(), self.version + 1, who

    def meta(self, item="FILE1"):
        if item == "FOLDER1":
            return {"id": "FOLDER1", "name": "Capy Course", "folder": {}, "parentReference": {"driveId": "DRIVE1"}}
        return {"id": "FILE1", "name": "Capy Course Management Excel.xlsx", "size": len(self.content),
                "eTag": f'"e{self.version}"', "cTag": f'"c{self.version}"', "file": {},
                "lastModifiedDateTime": "2026-12-02T12:14:29Z", "lastModifiedBy": {"user": {"displayName": self.by}},
                "parentReference": {"driveId": "DRIVE1", "id": "FOLDER1"}}

    def __call__(self, method, url, headers=None, body=None, timeout=60, redirect=True):
        ok = lambda data: (200, {}, json.dumps(data).encode("utf-8"))
        if url.startswith("https://download.example/"):      # like OneDrive's download server: no sign-in key
            if (headers or {}).get("Authorization"):
                return 401, {}, b""
            self.downloads += 1
            return 200, {}, self.content
        if url.endswith("/devicecode"):
            return ok({"device_code": "DEV", "user_code": "ABCD-1234", "verification_uri": "https://www.microsoft.com/link",
                       "expires_in": 900, "interval": 5})
        if url.endswith("/token"):
            form = parse_qs(body.decode("utf-8"))
            if self.refuse_token and form["grant_type"][0] == "refresh_token":
                return 400, {}, b'{"error": "invalid_grant"}'
            return ok({"access_token": "ACCESS", "refresh_token": "REFRESH", "expires_in": 3600})
        assert headers.get("Authorization") == "Bearer ACCESS"
        if "/shares/" in url:
            return ok(self.meta("FOLDER1"))
        if url.split("?")[0].endswith("/items/FOLDER1/children"):
            return ok({"value": [self.meta(), {"id": "TXT", "name": "notes.txt", "file": {}}]})
        if url.split("?")[0].endswith("/items/FILE1/content"):
            if method == "GET":                                # OneDrive answers with "fetch it there"
                return 302, {"Location": "https://download.example/FILE1?made-up"}, b""
            if self.change_before_upload:
                self.edit_in_excel()
            if headers.get("If-Match") != f'"e{self.version}"':
                return 412, {}, b"{}"
            if self.locked:
                return 423, {}, b'{"error": {"code": "resourceLocked"}}'
            self.content, self.version, self.by, self.uploads = body, self.version + 1, "Capy app", self.uploads + 1
            return ok(self.meta())
        if url.split("?")[0].endswith("/items/FILE1"):
            return ok(self.meta())
        if url.split("?")[0].endswith("/items/FOLDER1"):
            return ok(self.meta("FOLDER1"))
        raise AssertionError(f"unexpected call {method} {url}")


@pytest.fixture
def fake(monkeypatch):
    f = FakeOneDrive()
    monkeypatch.setattr(od, "http", f)
    monkeypatch.setattr(sync, "SETTLE_SECONDS", 0)
    return f


def connect(admin, fake):
    """Sign in, open the folder, choose the file, import it once (all through the Data page)."""
    r = post(admin, "/data/onedrive/signin")
    assert r.headers["Location"].endswith("/data/onedrive/signin")
    page = admin.get("/data/onedrive/signin")                       # approved at once by the fake
    assert page.status_code == 302
    page = post(admin, "/data/onedrive/folder", {"link": LINK}).data.decode()
    assert "Capy Course Management Excel.xlsx" in page and "notes.txt" not in page
    post(admin, "/data/onedrive/file", {"drive": "DRIVE1", "item": "FILE1", "folder_name": "Capy Course"})
    assert "Import the file once first" in admin.get("/data/").data.decode()
    import_from_onedrive(admin)


def import_from_onedrive(admin):
    page = post(admin, "/data/onedrive/import").data.decode()
    payload = re.search(r'name="payload" value="([^"]+)"', page).group(1)
    post(admin, "/data/import/save", {"payload": payload})


def state(app):
    with app.app_context():
        return sync.config(get_db())


def tick(app):
    with app.app_context():
        return sync.tick(get_db(), app.config["EXCEL_DIR"])


def test_sign_in_choose_the_file_and_import_it(admin, app, fake):
    connect(admin, fake)
    s = state(app)
    assert s["connected"] and s["state"] == "ok" and s["name"] == "Capy Course Management Excel.xlsx"
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM tutors") == 2                  # the made-up workbook came in
        assert db.value("SELECT COUNT(*) FROM import_log") == 1
        assert not any(k.startswith("onedrive_") for k in (r["key"] for r in snapshot(db)["tables"]["settings"]))
    assert "Up to date" in admin.get("/data/").data.decode()


def test_a_change_in_the_app_goes_into_the_file_by_itself(admin, app, fake):
    connect(admin, fake)
    assert tick(app)["push"] == "done"                                       # the import's own changes go out
    add(admin, "rate", {"subject": "Japanese", "class_type": "Private", "price": "70000", "admin_fee": "5000"})
    assert state(app)["pending"] >= 1
    assert tick(app)["push"] is None                                         # not before "every 5 minutes"
    with app.app_context():
        sync.put(get_db(), last_push="2026-01-01T00:00:00+00:00")
    assert tick(app)["push"] == "done" and fake.uploads == 2
    ws = load_workbook(BytesIO(fake.content))[SETUP]
    assert "Japanese" in [ws[f"AK{r}"].value for r in range(6, 26)]          # the new course rate, in the file
    assert state(app)["pending"] == 0 and tick(app)["push"] is None          # nothing new: no upload
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM export_log WHERE file LIKE 'onedrive/%'") == 2
        assert db.value("SELECT COUNT(*) FROM change_log WHERE entity = 'onedrive_excel'") == 2


def test_edits_typed_in_the_excel_pause_the_updates_until_imported(admin, app, fake):
    connect(admin, fake)
    fake.edit_in_excel("Tutor Two (made-up)")
    post(admin, "/data/onedrive/check")
    s = state(app)
    assert s["state"] == "edits" and s["edit_by"] == "Tutor Two (made-up)"
    assert "needs you" in admin.get("/").data.decode()                       # the red card on Home
    add(admin, "rate", {"subject": "Japanese", "class_type": "Private", "price": "70000", "admin_fee": "5000"})
    with app.app_context():
        assert sync.push(get_db(), app.config["EXCEL_DIR"], "test", force=True) == "edits"
    assert fake.uploads == 0 and fake.by == "Tutor Two (made-up)"                         # their edits were not written over
    import_from_onedrive(admin)
    assert state(app)["state"] == "ok"
    with app.app_context():
        assert get_db().setting("school_name") == "Edited in Excel (made-up)"   # her edit is in the app
    assert post(admin, "/data/onedrive/update").status_code == 302 and fake.uploads == 1


def test_a_save_in_the_meantime_is_never_written_over(admin, app, fake):
    connect(admin, fake)
    fake.change_before_upload = True                                          # someone saves during the update
    with app.app_context():
        assert sync.push(get_db(), app.config["EXCEL_DIR"], "test", force=True) == "edits"
    assert fake.uploads == 0 and state(app)["state"] == "edits"


def test_a_copy_that_fails_its_check_is_not_written(admin, app, fake, monkeypatch):
    connect(admin, fake)
    import capy.excel_export as xe
    monkeypatch.setattr(xe, "verify", lambda *a, **k: ["made-up problem"])
    before = fake.content
    with app.app_context():
        assert sync.push(get_db(), app.config["EXCEL_DIR"], "test", force=True) == "failed"
    assert fake.content == before and state(app)["state"] == "failed"


def test_undo_last_update_puts_the_file_back(admin, app, fake):
    connect(admin, fake)
    before = fake.content
    post(admin, "/data/onedrive/update")
    assert fake.content != before
    post(admin, "/data/onedrive/undo")
    assert fake.content == before
    fake.edit_in_excel("Tutor Two (made-up)")                                              # changed since: no second undo
    post(admin, "/data/onedrive/update")


def test_the_times_are_typed_by_the_owner(admin, app, fake):
    connect(admin, fake)
    post(admin, "/data/onedrive/times", {"update_n": "2", "update_unit": "hours", "update_on": "1",
                                         "check_n": "1", "check_unit": "days", "check_on": "1"})
    s = state(app)
    assert (s["update"], s["check"]) == ({"n": 2, "unit": "hours", "on": True}, {"n": 1, "unit": "days", "on": True})
    assert "at least 1" in post(admin, "/data/onedrive/times", {"update_n": "0", "update_unit": "minutes",
                                                                "check_n": "1", "check_unit": "days"},
                                follow_redirects=True).data.decode()
    post(admin, "/data/onedrive/times", {"update_n": "5", "update_unit": "minutes", "check_n": "5",
                                         "check_unit": "minutes"})                 # both switched off
    add(admin, "rate", {"subject": "Japanese", "class_type": "Private", "price": "70000", "admin_fee": "5000"})
    assert tick(app) == {"check": None, "push": None}


def test_an_ended_sign_in_is_shown_and_nothing_is_written(admin, app, fake):
    connect(admin, fake)
    with app.app_context():
        sync.put(get_db(), last_push="2026-01-01T00:00:00+00:00")
        db = get_db()
        token = json.loads(db.setting("onedrive_token"))
        db.set_setting("onedrive_token", json.dumps({**token, "expires_at": 0}))
        db.commit()
    fake.refuse_token = True
    add(admin, "rate", {"subject": "Japanese", "class_type": "Private", "price": "70000", "admin_fee": "5000"})
    tick(app)
    assert state(app)["state"] == "signin" and fake.uploads == 0


def test_practice_data_never_goes_into_the_file(admin, app, fake):
    connect(admin, fake)
    from test_practice import add_practice
    add_practice(app)
    post(admin, "/data/onedrive/update")
    ws = load_workbook(BytesIO(fake.content))[SETUP]
    assert not any("Practice" in str(ws[f"A{r}"].value or "") for r in range(6, 56))


def test_a_file_open_for_editing_is_tried_again_later_not_every_tick(admin, app, fake):
    """Found on the owner's file (2 Dec 2026): OneDrive refuses to replace a file open in Excel online (HTTP 423). The
    update is not written, nothing is lost, and the next try waits 2 minutes (not a download every 15 seconds)."""
    connect(admin, fake)
    fake.locked = True
    assert tick(app)["push"] == "busy" and fake.uploads == 0
    s = state(app)
    assert s["state"] == "busy" and s["detail"] == "onedrive.e_locked" and s["pending"] > 0
    import os
    work = os.path.join(app.config["EXCEL_DIR"], "onedrive")
    assert not [f for f in os.listdir(work) if f.startswith(("before_", "after_"))]   # no work copies left behind
    downloads = fake.downloads
    assert tick(app)["push"] is None and fake.downloads == downloads             # waits for the next try
    fake.locked = False
    with app.app_context():
        sync.put(get_db(), retry_at="2026-01-01T00:00:00+00:00")                 # two minutes later
    assert tick(app)["push"] == "done" and fake.uploads == 1 and state(app)["state"] == "ok"


def test_a_save_by_excel_itself_is_not_an_edit(admin, app, fake):
    """Found on the owner's file (2 Dec 2026): Excel saves the file by itself when it is only opened (it works out
    today's date, the exchange rate … again). Nothing typed changed: no pause, the updates go on."""
    connect(admin, fake)
    fake.edit_in_excel("Excel online (made-up)", {"YEAR!Z50": "worked out again (made-up)"})   # not a typed cell
    post(admin, "/data/onedrive/check")
    assert state(app)["state"] == "ok"
    assert post(admin, "/data/onedrive/update").status_code == 302 and fake.uploads == 1      # not refused as edits
    fake.edit_in_excel("Excel online (made-up)", {"YEAR!Z50": "again (made-up)"})
    add(admin, "rate", {"subject": "Japanese", "class_type": "Private", "price": "70000", "admin_fee": "5000"})
    with app.app_context():
        sync.put(get_db(), last_push="2026-01-01T00:00:00+00:00")
    assert tick(app)["push"] == "done" and fake.uploads == 2                                   # also by the timer
    fake.edit_in_excel()                                                                       # a typed edit: pauses
    post(admin, "/data/onedrive/check")
    assert state(app)["state"] == "edits"
