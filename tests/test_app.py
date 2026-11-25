"""The app from the outside: sign-in, roles, preview -> save -> undo, pages in both languages, safety headers."""
import json
import re

from capy.i18n import texts
from conftest import keep_csrf, post

TUTOR = {"name": "Tutor One", "slip_name": "Kak One", "email": "one@example.com", "courses": ["English"],
         "active": "1", "bank": "BCA", "account_number": "123", "account_holder": "Tutor One"}


def add(client, entity, values, row_id=None):
    url = f"/edit/{entity}/{row_id}" if row_id else f"/edit/{entity}/new"
    page = post(client, url, {**values, "step": "preview"})
    assert page.status_code == 200 and b"before_fp" in page.data, page.data[:500]
    fp = re.search(rb'name="before_fp" value="([0-9a-f]*)"', page.data).group(1).decode()
    return post(client, url, {**values, "step": "save", "before_fp": fp})


def test_both_languages_have_the_same_texts():
    assert set(texts("en")) == set(texts("id"))


def test_first_visit_goes_to_setup_then_login(client):
    assert client.get("/").headers["Location"].endswith("/login?next=/")
    assert client.get("/login").headers["Location"].endswith("/setup")


def test_safety_headers(client):
    r = client.get("/setup")
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"


def test_form_without_its_key_is_refused(client):
    assert client.post("/setup", data={"name": "x"}).status_code == 400


def test_every_admin_page_shows_in_both_languages(admin):
    for lang in ("en", "id"):
        admin.get(f"/lang/{lang}")
        for url in ("/", "/students", "/tutors", "/rates", "/settings", "/data/", "/profile", "/guide", "/whats-new",
                    "/edit/student/new", "/edit/tutor/new", "/edit/rate/new", "/edit/settings/1", "/students.csv"):
            r = admin.get(url)
            assert r.status_code == 200, (lang, url, r.status_code)


def test_add_tutor_and_student_with_preview_then_undo(admin, app):
    r = add(admin, "tutor", TUTOR)
    assert r.status_code == 302 and "/tutors/" in r.headers["Location"]
    tutor_id = int(r.headers["Location"].rsplit("/", 1)[1])
    assert b"Tutor One" in admin.get(r.headers["Location"]).data
    r = add(admin, "student", {"name": "Student A", "tutor_id": str(tutor_id), "class_type": "Private",
                               "price_currency": "IDR", "status": "active"})
    page = admin.get(r.headers["Location"]).data
    assert b"Student A" in page and b"Rp 40,000" in page          # English Private 45,000 - 5,000, worked out
    log_id = int(re.search(rb"/undo/(\d+)", page).group(1))
    admin.post(f"/undo/{log_id}", data={"csrf": "test-csrf"})
    assert b"Student A" not in admin.get("/students").data


def test_preview_does_not_save(admin):
    post(admin, "/edit/tutor/new", {**TUTOR, "step": "preview"})
    assert b"Tutor One" not in admin.get("/tutors").data


def test_change_by_someone_else_meanwhile_is_refused(admin):
    tid = int(add(admin, "tutor", TUTOR).headers["Location"].rsplit("/", 1)[1])
    r = post(admin, f"/edit/tutor/{tid}", {**TUTOR, "bank": "BRI", "step": "save", "before_fp": "stale"})
    assert r.status_code == 200 and b"BRI" not in admin.get(f"/tutors/{tid}").data


def test_tutor_and_student_sign_in_and_see_only_their_part(admin, client, app):
    tid = int(add(admin, "tutor", TUTOR).headers["Location"].rsplit("/", 1)[1])
    sid = int(add(admin, "student", {"name": "Student A", "tutor_id": str(tid), "class_type": "Private",
                                     "price_currency": "IDR", "status": "active"}).headers["Location"].rsplit("/", 1)[1])
    other = int(add(admin, "student", {"name": "Student B", "class_type": "Private", "price_currency": "IDR",
                                       "status": "active"}).headers["Location"].rsplit("/", 1)[1])
    code = re.search(rb'class="code">([A-Z0-9]{8})<', admin.get(f"/tutors/{tid}").data).group(1).decode()
    post(admin, "/logout")
    keep_csrf(client)
    # first time: the code alone, then choose a password
    assert post(client, "/login", {"login": code}).headers["Location"].endswith("/first-time")
    post(client, "/first-time", {"password": "tutorpass1", "password2": "tutorpass1"})
    keep_csrf(client)
    assert b"Student A" in client.get("/").data
    assert client.get(f"/students/{sid}").status_code == 200
    assert client.get(f"/students/{other}").status_code == 403
    assert client.get("/tutors").status_code == 403
    # next time: e-mail + password
    post(client, "/logout")
    keep_csrf(client)
    assert post(client, "/login", {"login": "one@example.com", "password": "tutorpass1"}).headers["Location"] == "/"


def test_five_wrong_passwords_lock_the_account(admin, client):
    post(admin, "/logout")
    keep_csrf(client)
    for _ in range(5):
        post(client, "/login", {"login": "owner@example.com", "password": "wrong"})
    r = post(client, "/login", {"login": "owner@example.com", "password": "secret123"}, follow_redirects=True)
    assert b"Wait 15 minutes" in r.data


def test_backup_and_restore_round_trip(admin):
    add(admin, "tutor", TUTOR)
    backup = admin.get("/data/backup.json").data
    data = json.loads(backup)
    assert len(data["tables"]["tutors"]) == 1 and "secret_key" not in json.dumps(data["tables"]["settings"])
    from io import BytesIO
    page = post(admin, "/data/restore", {"backup": (BytesIO(backup), "b.json")}, content_type="multipart/form-data")
    payload = re.search(rb'name="payload" value="([^"]+)"', page.data).group(1).decode()
    r = post(admin, "/data/restore/save", {"payload": payload})
    assert r.status_code == 302
    page = admin.get("/data/")
    assert b"Before a restore" in page.data and b"Tutor One" not in page.data
    assert b"Tutor One" in admin.get("/tutors").data          # the restored data is all there
