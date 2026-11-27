"""Milestone 3: pay before the lesson (made-up data only; files are tiny made-up images)."""
import re
from datetime import date, timedelta
from io import BytesIO

from capy.db import get_db
from conftest import CSRF, keep_csrf, post
from test_app import add, add_student, add_tutor

NOSHOW = "No show · not paid".encode()
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64                     # starts like a PNG; enough for the type check


def signed_in(app, admin, page_url, password):
    """A second browser for the student / tutor, so the admin stays signed in."""
    code = re.search(rb'class="code">([A-Z0-9]{8})<', admin.get(page_url).data).group(1).decode()
    c = app.test_client()
    keep_csrf(c)
    post(c, "/login", {"login": code})
    post(c, "/first-time", {"password": password, "password2": password})
    keep_csrf(c)
    return c


def setup(admin, app):
    tid = add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid)
    add(admin, "slot", {"student_id": str(cid), "weekday": str((date.today().weekday() + 1) % 7), "start_time": "16:00",
                        "minutes": "60", "tz": "+7", "active": "1"})
    with app.app_context():
        lid = get_db().value("SELECT id FROM lessons WHERE student_id = ? ORDER BY start_utc LIMIT 1", cid)
    sent = []
    app.config["MAIL_SENDER"] = lambda to, subject, body: sent.append((to, subject)) or True
    return tid, pid, cid, lid, sent


def send_proof(student, lid, data=PNG):
    return post(student, "/pay", {"lesson": str(lid), "note": "BCA", "proof": (BytesIO(data), "proof.png")},
                content_type="multipart/form-data")


def lesson_value(app, lid, col):
    with app.app_context():
        return get_db().value(f"SELECT {col} FROM lessons WHERE id = ?", lid)


def test_proof_sent_mail_then_accepted(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    page = student.get("/pay").data
    assert b"Rp 45,000" in page and b"Send payment proof" in page
    send_proof(student, lid)
    assert lesson_value(app, lid, "pay_status") == "pending"
    assert sent and "new payment proof" in sent[0][1] and sent[0][0] == "owner@example.com"
    payments = admin.get("/payments").data
    assert b"Student A" in payments and b"Accept payment" in payments
    with app.app_context():
        payment_id = get_db().value("SELECT id FROM payments")
    post(admin, f"/payments/{payment_id}/confirm", {"paid_into": ""})
    assert lesson_value(app, lid, "pay_status") == "paid" and lesson_value(app, lid, "paid_how") == "proof"
    assert b"Paid" in student.get(f"/lessons/{lid}").data


def test_rejected_proof_shows_the_reason_and_can_be_reopened(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    send_proof(student, lid)
    with app.app_context():
        payment_id = get_db().value("SELECT id FROM payments")
    post(admin, f"/payments/{payment_id}/reject", {"reason": "Amount is wrong"})
    assert lesson_value(app, lid, "pay_status") is None
    assert b"Amount is wrong" in student.get("/pay").data
    post(admin, f"/payments/{payment_id}/reopen", {})
    assert lesson_value(app, lid, "pay_status") == "pending"


def test_only_photos_and_pdfs_and_only_the_own_proof(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    send_proof(student, lid, b"MZ this is not a photo")
    assert lesson_value(app, lid, "pay_status") is None
    send_proof(student, lid)
    with app.app_context():
        payment_id = get_db().value("SELECT id FROM payments")
    assert student.get(f"/payments/{payment_id}/proof").status_code == 200
    other_pid, _ = add_student(admin, name="Student B", tutor_id=tid)
    other = signed_in(app, admin, f"/students/{other_pid}", "studpass2")
    assert other.get(f"/payments/{payment_id}/proof").status_code == 403
    assert other.get("/payments").status_code == 403


def test_unpaid_at_the_start_is_no_show_for_student_and_tutor_until_marked_paid(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    r = add(admin, "lesson", {"student_id": str(cid), "day": yesterday, "start_time": "10:00", "minutes": "60",
                              "tz": "+7", "status": "scheduled"})
    past = int(r.headers["Location"].rsplit("/", 1)[1])
    tutor = signed_in(app, admin, f"/tutors/{tid}", "tutorpass1")
    assert NOSHOW in tutor.get(f"/lessons/{past}").data
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    assert NOSHOW in student.get(f"/lessons/{past}").data
    add(admin, "lesson_pay", {"pay_status": "paid", "pay_note": "proof by WhatsApp"}, row_id=past)
    assert lesson_value(app, past, "paid_how") == "hand"
    assert b"No show" not in tutor.get(f"/lessons/{past}").data
    # and back to not paid
    add(admin, "lesson_pay", {"pay_status": "", "pay_note": ""}, row_id=past)
    assert NOSHOW in tutor.get(f"/lessons/{past}").data


def test_no_show_rule_can_be_switched_off(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    past = int(add(admin, "lesson", {"student_id": str(cid), "day": yesterday, "start_time": "10:00", "minutes": "60",
                                     "tz": "+7", "status": "scheduled"}).headers["Location"].rsplit("/", 1)[1])
    with app.app_context():
        db = get_db()
        db.set_setting("noshow_hours", -1)
        db.commit()
    assert b"No show" not in admin.get(f"/lessons/{past}").data


def test_settings_page_has_three_parts_each_with_its_own_button(admin, app):
    page = admin.get("/settings").data
    for part in (b'id="school"', b'id="payments"', b'id="accounts"'):
        assert part in page
    assert page.count(b"/edit/settings/1") == 1 and page.count(b"/edit/pay_settings/1") == 1
    # an old "new" address leads to the one existing record
    assert admin.get("/edit/settings/new").headers["Location"].endswith("/edit/settings/1")


def test_admin_saves_school_details_and_payment_settings_separately(admin, app):
    school = {"admin_fee_default": "5000", "start_date": "", "slip_footer": "", "signed_by": "", "healthy_hours": "30"}
    assert add(admin, "settings", school, row_id=1).status_code == 302
    pay = {"payment_info": "BCA 000 (made-up)", "noshow_hours": "2", "notify_email": "proofs@example.com",
           "payment_rule": "warn", "rule_days": "7"}
    assert add(admin, "pay_settings", pay, row_id=1).status_code == 302
    brand = {"school_name": "Kursus Contoh", "app_name": "Contoh App", "brand_color": "teal"}     # the brand: its own
    assert add(admin, "brand", brand, row_id=1).status_code == 302
    with app.app_context():
        db = get_db()
        assert db.setting("payment_info") == "BCA 000 (made-up)" and db.setting("noshow_hours") == "2"
        assert db.setting("school_name") == "Kursus Contoh" and db.setting("notify_email") == "proofs@example.com"
    page = admin.get("/settings").data
    assert b'data-brand="teal"' in page and b"Contoh App" in page
    assert b"BCA 000 (made-up)" in admin.get("/settings").data


def test_email_for_proofs_is_written_in_the_box_and_hidden_behind_dots(admin, app):
    # never "empty = default": the box starts with the admin tutor's own e-mail, and can't be saved empty
    form = admin.get("/edit/pay_settings/1").data
    assert b'value="owner@example.com"' in form and b"data-reveal" in form and b'class="masked"' in form
    page = admin.get("/settings").data
    assert b'class="secret' in page and b"owner@example.com" in page
    r = post(admin, "/edit/pay_settings/1", {"payment_info": "", "noshow_hours": "0", "notify_email": "",
                                             "step": "preview", "row_id": "1"})
    assert b"form.required" not in r.data and r.status_code == 200 and b"has-error" in r.data


def test_accept_and_reject_can_be_undone(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    send_proof(student, lid)
    with app.app_context():
        payment_id = get_db().value("SELECT id FROM payments")
    page = post(admin, f"/payments/{payment_id}/confirm", {"paid_into": ""}, follow_redirects=True).data
    assert lesson_value(app, lid, "pay_status") == "paid"
    log_id = int(re.search(rb"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}", {})                                    # misclick: Undo
    assert lesson_value(app, lid, "pay_status") == "pending"
    page = post(admin, f"/payments/{payment_id}/reject", {"reason": "Wrong amount"}, follow_redirects=True).data
    assert lesson_value(app, lid, "pay_status") is None
    log_id = int(re.search(rb"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}", {})
    assert lesson_value(app, lid, "pay_status") == "pending"


ACCOUNT = {"name": "Capycourse IDR (made-up)", "bank": "BCA", "account_number": "0012345678", "holder": "Made Up",
           "currency": "IDR", "show_students": "1"}


def test_payment_accounts_are_a_list_add_remove_restore(admin, app):
    r = add(admin, "account", ACCOUNT)
    assert r.headers["Location"].endswith("/settings#accounts")           # the accounts are part of Settings
    page = admin.get("/settings").data
    assert b"0012345678" in page                                          # leading zeros stay
    with app.app_context():
        aid = get_db().value("SELECT id FROM payment_accounts WHERE name = ?", ACCOUNT["name"])
    post(admin, f"/settings/accounts/{aid}/remove", {})
    with app.app_context():
        assert get_db().value("SELECT active FROM payment_accounts WHERE id = ?", aid) == 0
    page = admin.get("/settings").data
    log_id = int(re.search(rb"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}", {})                                    # Undo the remove
    with app.app_context():
        assert get_db().value("SELECT active FROM payment_accounts WHERE id = ?", aid) == 1
    post(admin, f"/settings/accounts/{aid}/remove", {})
    post(admin, f"/settings/accounts/{aid}/restore", {})
    with app.app_context():
        assert get_db().value("SELECT active FROM payment_accounts WHERE id = ?", aid) == 1
    assert b"There is already an account with this name" in post(
        admin, "/edit/account/new", {**ACCOUNT, "step": "preview"}).data


def test_students_see_the_accounts_with_numbers_on_the_pay_page(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    add(admin, "account", ACCOUNT)
    add(admin, "account", {**ACCOUNT, "name": "Hidden (made-up)", "account_number": "999", "show_students": ""})
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    page = student.get("/pay").data
    assert b"0012345678" in page and b"Copy number" in page and b"999" not in page


def test_payment_pages_show_in_both_languages(admin, app):
    tid, pid, cid, lid, sent = setup(admin, app)
    student = signed_in(app, admin, f"/students/{pid}", "studpass1")
    send_proof(student, lid)
    for lang in ("en", "id"):
        admin.get(f"/lang/{lang}")
        student.get(f"/lang/{lang}")
        for url in ("/payments", "/payments?status=confirmed", "/payments?status=rejected", f"/lessons/{lid}",
                    f"/edit/lesson_pay/{lid}", "/settings", "/edit/settings/1", "/"):
            assert admin.get(url).status_code == 200, (lang, url)
        for url in ("/pay", "/", f"/lessons/{lid}"):
            assert student.get(url).status_code == 200, (lang, url)
    assert CSRF
