"""Milestone 5 (version 0.7): ready for real use: a device limit on sign-ins, the health page, the daily self-check
with its red card and e-mail, the phone's home screen (name, icon, offline page) and the invitation message.
MADE-UP data only."""
import json

from capy.db import get_db
from conftest import keep_csrf, post
from test_app import add, add_student


def test_one_device_cannot_try_sign_ins_without_end(admin, client):
    post(admin, "/logout")
    keep_csrf(client)
    for _ in range(20):
        post(client, "/login", {"login": "ZZZZZZZZ", "password": "wrong-pass"})     # codes that don't exist
    r = post(client, "/login", {"login": "owner@example.com", "password": "secret123"}, follow_redirects=True)
    assert b"Too many wrong sign-ins from this device" in r.data              # even the right password waits


def test_health_and_the_daily_timer_need_no_personal_data(client, monkeypatch):
    r = client.get("/health")
    assert r.status_code == 200 and r.json["ok"] and r.json["database"] and "version" in r.json
    assert client.get("/cron/self-check").status_code == 403                  # no secret set: closed
    monkeypatch.setenv("CRON_SECRET", "made-up-secret")
    assert client.get("/cron/self-check", headers={"Authorization": "Bearer wrong"}).status_code == 403
    ok = client.get("/cron/self-check", headers={"Authorization": "Bearer made-up-secret"})
    assert ok.status_code == 200 and "problems" in ok.json


def test_the_self_check_shows_a_red_card_and_mails_each_new_problem_once(admin, app):
    sent = []
    app.config["MAIL_SENDER"] = lambda to, subject, body: sent.append(subject) or True
    home = admin.get("/").data.decode()                                       # no exchange rate in a test: a problem
    assert "alert-card" in home and "exchange rate" in home
    assert len(sent) == 1
    admin.get("/")                                                            # the same day: not again
    post(admin, "/settings/self-check")                                       # checked again: the same problem
    assert len(sent) == 1
    with app.app_context():
        db = get_db()
        db.run("INSERT INTO rates (day, idr_per_ntd, source) VALUES (date('now'), '500', 'test')")
        db.commit()
    r = post(admin, "/settings/self-check", follow_redirects=True)
    assert b"Self-check: all OK" in r.data and b"alert-card" not in admin.get("/").data
    settings = admin.get("/settings").data.decode()
    assert 'id="selfcheck"' in settings and "All OK" in settings


def test_the_app_can_go_on_the_phones_home_screen(client, admin):
    m = json.loads(client.get("/manifest.webmanifest").data)
    assert m["name"] == "Capy Course" and m["display"] == "standalone" and len(m["icons"]) == 3
    icon = client.get("/brand/icon-192.png")
    assert icon.status_code == 200 and icon.data[:4] == b"\x89PNG"
    assert client.get("/brand/icon-77.png").status_code == 404
    sw = client.get("/sw.js")
    assert sw.mimetype == "text/javascript" and b"/offline" in sw.data
    assert b"You are offline" in client.get("/offline").data
    page = admin.get("/profile").data.decode()
    assert 'rel="manifest"' in page and 'id="install"' in page


def test_the_invitation_message_has_the_code_and_a_whatsapp_link(admin, client, app):
    pid, cid = add_student(admin, name="Student A")
    add(admin, "student", {"name": "Student A", "phone": "0812-3456 7890"}, row_id=pid)
    with app.app_context():
        code = get_db().value("SELECT code FROM users WHERE id = ?", pid)
    page = admin.get(f"/invite/{pid}?lang=en").data.decode()
    assert code in page and "Hello Student A" in page and "https://wa.me/6281234567890?text=" in page
    assert "only on this PC" in page                                         # no address yet
    bad = post(admin, "/edit/brand/1", {"school_name": "X", "app_name": "Y", "brand_color": "blue",
                                        "app_url": "capy.example", "step": "preview"})
    assert b"has-error" in bad.data
    add(admin, "brand", {"school_name": "Kursus Contoh", "app_name": "Contoh", "brand_color": "blue",
                         "app_url": "https://contoh.example/"}, row_id=1)
    page = admin.get(f"/invite/{pid}?lang=id").data.decode()
    assert "https://contoh.example" in page and "Halo Student A" in page and "only on this PC" not in page
    assert f"/invite/{pid}" in admin.get(f"/students/{pid}").data.decode()
