r"""Screenshots of every page type, PC and phone, light and dark (guideline chapter 8: after every UI change).

Runs a separate copy of the app on 127.0.0.1:5056 with a TEMPORARY database and made-up test records (never the
owner's data), and drives Microsoft Edge (already in Windows) headless through Playwright from the project .venv.
Usage: .venv\Scripts\python.exe scripts\screenshots.py <output folder>
"""
import os
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.pop("VERCEL", None)
os.environ.pop("DATABASE_URL", None)

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from capy import create_app  # noqa: E402

PORT = 5056
BASE = f"http://127.0.0.1:{PORT}"
PAGES = [("home", "/"), ("students", "/students"), ("student", "/students/1"), ("tutors", "/tutors"),
         ("tutor", "/tutors/1"), ("rates", "/rates"), ("form-student", "/edit/student/1"), ("data", "/data/"),
         ("profile", "/profile"), ("guide", "/guide"), ("settings", "/settings")]


def seed(app):
    """Made-up test records only."""
    from werkzeug.security import generate_password_hash
    from capy.db import get_db, now_utc
    with app.app_context():
        db = get_db()
        db.insert("users", {"role": "admin", "name": "Test Owner", "email": "owner@example.com", "code": "TESTADM1",
                            "password_hash": generate_password_hash("screens123"), "created_at": now_utc()})
        for i, (name, course, free) in enumerate([("Test Tutor A", "English", 0), ("Test Tutor B", "Mandarin", 1)]):
            uid = db.insert("users", {"role": "tutor", "name": name, "code": f"TESTTUT{i}", "created_at": now_utc()})
            tid = db.insert("tutors", {"user_id": uid, "slip_name": name, "admin_fee_free": free, "bank": "BCA",
                                       "account_number": "0000", "account_holder": name, "started_on": "2026-01-05"})
            db.insert("tutor_courses", {"tutor_id": tid, "subject": course})
        rows = [("Test Student One", 1, "Private", None, None, "IDR", "active"),
                ("Test Student Two with a much longer name", 1, "Kids", 60000, None, "IDR", "break"),
                ("Test Student Three", 2, "Group", 400, 30, "NTD", "active"),
                ("Test Student Four", None, "Private", None, None, "IDR", "stopped")]
        for i, (name, tid, ct, price, admin, cur, status) in enumerate(rows):
            uid = db.insert("users", {"role": "student", "name": name, "code": f"TESTSTU{i}", "created_at": now_utc()})
            db.insert("students", {"user_id": uid, "tutor_id": tid, "class_type": ct, "price": price, "admin_fee": admin,
                                   "price_currency": cur, "status": status, "level": "SMA 2", "parent_name": "Test Parent"})
        db.commit()


def main(out):
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="capy-shots-")
    app = create_app({"SQLITE_PATH": os.path.join(tmp, "shots.sqlite3"), "TESTING": True})
    seed(app)
    server = make_server("127.0.0.1", PORT, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            for device, size in (("pc", {"width": 1280, "height": 860}), ("phone", {"width": 390, "height": 844})):
                for theme in ("light", "dark"):
                    ctx = browser.new_context(viewport=size, color_scheme=theme, device_scale_factor=1)
                    page = ctx.new_page()
                    page.goto(BASE + "/login")
                    page.screenshot(path=os.path.join(out, f"{device}-{theme}-login.png"), full_page=True)
                    page.fill("#login", "owner@example.com")
                    page.fill("#password", "screens123")
                    page.click("button[type=submit]")
                    page.wait_for_url(BASE + "/")
                    for name, path in PAGES:
                        page.goto(BASE + path)
                        page.screenshot(path=os.path.join(out, f"{device}-{theme}-{name}.png"), full_page=True)
                    ctx.close()
            browser.close()
    finally:
        server.shutdown()
    print("screenshots in", out)


if __name__ == "__main__":
    main(sys.argv[1])
