r"""Screenshots of every page type, PC and phone, light and dark (guideline chapter 8: after every UI change).

Runs a separate copy of the app on 127.0.0.1:5056 with a TEMPORARY database and made-up test records (never the
owner's data), and drives Microsoft Edge (already in Windows) headless through Playwright from the project .venv.
Usage: .venv\Scripts\python.exe scripts\take_screenshots.py <output folder>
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
PAGES = [("home", "/"), ("schedule", "/schedule"), ("lesson", "/lessons/1"), ("to_report", "/to-report"),
         ("report_form", "/edit/report/1"), ("payments", "/payments"), ("students", "/students"),
         ("student", "/students/4"), ("course_form", "/edit/course/1"), ("tutors", "/tutors"), ("tutor", "/tutors/1"),
         ("rates", "/rates"), ("account_form", "/edit/account/new"), ("lesson_form", "/edit/lesson/1"), ("data", "/data/"), ("profile", "/profile"), ("guide", "/guide"),
         ("settings", "/settings"), ("pay_settings_form", "/edit/pay_settings/1")]
from datetime import date as _date  # noqa: E402
MONTH = _date.today().isoformat()[:7]
PAGES += [("tutor_pay", "/tutor-pay"), ("tutor_month", f"/tutor-pay/1/{MONTH}"),
          ("slip_id", f"/tutor-pay/1/{MONTH}/slip?lang=id"), ("slip_en", f"/tutor-pay/1/{MONTH}/slip?lang=en"),
          ("salary_form", f"/edit/salary/new?tutor=1&month={MONTH}"), ("correction_form", "/edit/correction/new?tutor=1"),
          ("brand_form", "/edit/brand/1"), ("logo", "/settings/logo"), ("slip_designer", "/edit/slip_layout/1"),
          ("invite", "/invite/4"), ("offline", "/offline"),
          ("fin_overview", "/money"), ("fin_overview_year", "/money?period=" + MONTH[:4]), ("fin_revenue", "/money/revenue"),
          ("fin_revenue_rows", "/money/revenue?view=rows"), ("fin_receivables", "/money/receivables?scope=all"), ("reminders", "/payments/reminders"),
          ("fin_expenses", "/money/expenses"), ("fin_cash", "/money/cash"), ("account_edit", "/edit/account/1"), ("monthly_report", "/students/4/report"), ("monthly_reports", "/students/reports"), ("expense_form", "/edit/expense/new"), ("free_slots", "/schedule/free"),
          ("hours_form", "/edit/teaching_hours/new?tutor=1"), ("settings_form", "/edit/settings/1"),
          ("learning", "/courses/1/learning"), ("learning_materials", "/courses/1/learning?tab=materials"),
          ("learning_tasks", "/courses/1/learning?tab=tasks"), ("unit_form", "/edit/unit/new?course=1"),
          ("task_form", "/edit/task/new?course=1"), ("score_form", "/edit/task_score/2"), ("to_score", "/tasks/to-score"),
          ("export_note", "/data/exports/2"), ("import_note", "/data/imports/1")]
STUDENT_PAGES = [("student_home", "/"), ("my_lessons", "/my-lessons"), ("pay", "/pay"), ("my_reports", "/my-reports"),
                 ("my_report", "/students/4/report"),
                 ("my_learning", "/my-learning"), ("my_tasks", "/courses/1/learning?tab=tasks"),
                 ("handin_form", "/edit/task_handin/4")]
TUTOR_PAGES = [("tutor_home", "/"), ("my_pay", "/my-pay"), ("tutor_own_month", f"/tutor-pay/1/{MONTH}"),
               ("tutor_student", "/students/4"), ("tutor_students", "/students"), ("tutor_free", "/schedule/free"),
               ("tutor_profile", "/profile"), ("tutor_learning", "/courses/1/learning")]


def make_png(width: int, height: int) -> bytes:
    """A plain made-up picture standing in for a payment proof."""
    import struct
    import zlib
    raw = b"".join(b"\x00" + bytes((200, 210, 225)) * width for _ in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def seed(app):
    """Made-up test records only: people with courses (one with two tutors), lessons, one proof waiting."""
    from werkzeug.security import generate_password_hash
    from capy.db import get_db, now_utc
    from capy import storage
    with app.app_context():
        db = get_db()
        db.insert("users", {"role": "admin", "name": "Test Owner", "email": "owner@example.com", "code": "TESTADM1",
                            "password_hash": generate_password_hash("screens123"), "created_at": now_utc()})
        for i, (name, course, free) in enumerate([("Test Tutor A", "English", 0), ("Test Tutor B", "Mandarin", 1)]):
            uid = db.insert("users", {"role": "tutor", "name": name, "code": f"TESTTUT{i}", "created_at": now_utc(),
                                      "password_hash": generate_password_hash("screens123")})
            tid = db.insert("tutors", {"user_id": uid, "slip_name": name, "admin_fee_free": free, "bank": "BCA",
                                       "account_number": "0000", "account_holder": name, "started_on": "2026-01-05"})
            db.insert("tutor_courses", {"tutor_id": tid, "subject": course})
        people = [("Test Student One", [(1, "English", "Private", None, None, "IDR", "active"),
                                        (2, "Mandarin", "Group", None, None, "IDR", "active")]),
                  ("Test Student Two with a much longer name", [(1, None, "Kids", 60000, None, "IDR", "break")]),
                  ("Test Student Three", [(2, None, "Group", 400, 30, "NTD", "active")]),
                  ("Test Student Four", [(None, None, "Private", None, None, "IDR", "stopped")])]
        made_up = {0: ("Test Student One Fullname", "0812 0000 0001", "test.one"),     # 0.15: full name, WA, LINE
                   2: ("Test Student Three Fullname", "0812 0000 0003", None)}
        for i, (name, courses) in enumerate(people):
            full, wa, line = made_up.get(i, (None, None, None))
            uid = db.insert("users", {"role": "student", "name": name, "code": f"TESTSTU{i}", "created_at": now_utc(),
                                      "level": "SMA 2", "full_name": full, "phone": wa, "line_id": line,
                                      **({"password_hash": generate_password_hash("screens123")} if i == 0 else {})})
            for tid, subject, ct, price, admin, cur, status in courses:
                db.insert("students", {"user_id": uid, "tutor_id": tid, "subject": subject, "class_type": ct,
                                       "price": price, "admin_fee": admin, "price_currency": cur, "status": status})
        from datetime import date
        db.set_setting("payment_info", "BCA 000 000 0000\na.n. Capy Course (made-up)")
        # 0.17: a made-up connected OneDrive file, paused by an "Excel edit" (the card and Home's red card show it;
        # nothing goes on the internet: the pages only read these settings)
        import json as _json
        for k, v in {"token": _json.dumps({"access_token": "made-up", "refresh_token": "made-up", "expires_at": 0}),
                     "drive": "DRIVE", "item": "FILE", "name": "Capy Course Management Excel.xlsx",
                     "folder_name": "Capy Course", "state": "edits", "edit_by": "Test Owner",
                     "edit_at": "2026-12-02T12:14:29+00:00", "last_push": "2026-12-02T11:30:00+00:00",
                     "last_push_who": "OneDrive (automatic)", "last_check": "2026-12-02T12:20:00+00:00",
                     "known_ctag": "made-up"}.items():
            db.set_setting(f"onedrive_{k}", v)
        db.insert("payment_accounts", {"name": "Capycourse IDR (test account 1)", "bank": "BCA", "account_number": "0001112223", "holder": "Test Owner", "currency": "IDR", "show_students": 1, "opening_balance": 5000000, "opening_date": (date.today().replace(day=1)).isoformat()})
        db.insert("payment_accounts", {"name": "Capycourse NTD (test account 2)", "currency": "NTD", "show_students": 1})
        # weekly times (made two weeks ago), the lessons from them, one reported, one "can't come"
        from datetime import date, timedelta
        from capy import schedule
        start = (date.today() - timedelta(days=14)).isoformat()
        for sid, wd, at in ((1, 0, "16:00"), (1, 3, "16:00"), (3, 1, "18:30"), (3, 4, "09:00")):
            db.insert("slots", {"student_id": sid, "weekday": wd, "start_time": at, "minutes": 60, "tz": "+7",
                                "active": 1, "created_on": start})
        schedule.make_lessons(db, date.today() - timedelta(days=7), date.today() + timedelta(days=28))
        past = db.all("SELECT id FROM lessons WHERE start_utc < ? ORDER BY start_utc", schedule.utc_now())
        if past:
            db.update("lessons", past[0]["id"], {"attendance": "present", "sessions": 1, "topic": "Simple past",
                                                 "homework": "Workbook page 12", "reported_at": now_utc(),
                                                 "reported_by": "Test Tutor A"})
        coming = db.all("SELECT id, student_id FROM lessons WHERE start_utc > ? ORDER BY start_utc", schedule.utc_now())
        if coming:
            db.update("lessons", coming[0]["id"], {"reply": "declined", "reply_at": now_utc()})
        # one proof waiting for a check (student one, their first coming lesson)
        own = [c for c in coming if c["student_id"] == 1]
        if own:
            name, kind = storage.save(make_png(360, 640))
            pid = db.insert("payments", {"user_id": 4, "amount": 45000, "currency": "IDR", "file": name,
                                         "file_type": kind, "note": "Paid with BCA (made-up)", "sent_at": now_utc(),
                                         "status": "pending"})
            db.insert("payment_lessons", {"payment_id": pid, "lesson_id": own[0]["id"]})
            db.update("lessons", own[0]["id"], {"pay_status": "pending", "payment_id": pid})
        db.set_setting("lessons_made_until", (date.today() + timedelta(days=28)).isoformat())
        # tutors' pay: every past lesson of tutor A reported, a bonus, a correction, part of the salary paid
        for row in db.all("SELECT id FROM lessons WHERE start_utc < ? AND tutor_id = 1", schedule.utc_now()):
            db.update("lessons", row["id"], {"attendance": "present", "sessions": 1, "reported_at": now_utc(),
                                             "reported_by": "Test Tutor A"})
        today = date.today().isoformat()
        db.insert("pay_records", {"tutor_id": 1, "day": today, "kind": "Bonus", "pay": 100000,
                                  "note": "Onboarding bonus (made-up)", "source": "app", "created_by": "Test Owner"})
        db.insert("pay_records", {"tutor_id": 1, "day": today, "kind": "Correction", "student_id": 1,
                                  "student_name": "Test Student One", "sessions": -1,
                                  "note": "One session too many (made-up)", "source": "app", "created_by": "Test Owner"})
        db.insert("salary_payments", {"tutor_id": 1, "month": today[:7], "paid_on": today, "amount": 50000,
                                      "paid_from": "Capycourse IDR (test account 1)", "source": "app",
                                      "created_by": "Test Owner"})
        db.insert("pay_records", {"tutor_id": 2, "day": today, "kind": "Lesson", "student_name": "Test Student Three",
                                  "paid_into": "Capycourse NTD (test account 2)", "source": "excel"})
        # the brand: a made-up logo (a plain drawn circle) and a tagline
        from io import BytesIO
        from PIL import Image, ImageDraw
        from capy.brand import add_logo
        im = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((10, 10, 290, 290), fill=(154, 95, 52, 255))
        ImageDraw.Draw(im).ellipse((90, 90, 210, 210), fill=(250, 240, 225, 255))
        buf = BytesIO()
        im.save(buf, "PNG")
        db.set_setting("logo_id", add_logo(db, buf.getvalue(), "Test Owner"))
        db.set_setting("tagline", "English and Mandarin lessons (made-up)")
        # 0.10: made-up expenses and teaching hours
        from capy.expenses import ensure_categories
        ensure_categories(db)
        for what, cat, amount, acc in (("Room rent (made-up)", "Rent", 1500000, "Capycourse IDR (test account 1)"),
                                       ("Printer paper (made-up)", "Teaching materials", 75000, None),
                                       ("Books from Taiwan (made-up)", "Teaching materials", 800,
                                        "Capycourse NTD (test account 2)")):
            db.insert("expenses", {"day": today, "category": cat, "what": what, "amount": amount, "paid_from": acc,
                                   "removed": 0, "source": "app", "created_by": "Test Owner"})
        for tid, wd, a, b, tz in ((1, 0, "14:00", "20:00", "+7"), (1, 3, "13:00", "19:00", "+7"),
                                  (1, 5, "09:00", "12:00", "+7"), (2, 1, "17:00", "21:00", "+8"),
                                  (2, 4, "08:00", "12:00", "+8")):
            db.insert("teaching_hours", {"tutor_id": tid, "weekday": wd, "start_time": a, "end_time": b, "tz": tz,
                                         "removed": 0})
        # 0.12: a made-up syllabus, materials and tasks in every state for Test Student One's English course
        units = [db.insert("syllabus_units", {"course_id": 1, "position": i, "title": t, "removed": 0})
                 for i, t in enumerate(("Greetings and introductions", "Colours and shapes", "Numbers 1-20",
                                        "My family", "Daily routines"), start=1)]
        if past:
            db.update("lessons", past[0]["id"], {"unit_id": units[0]})
        for title, url, u in (("Workbook unit 1 (made-up link)", "https://example.com/workbook-1.pdf", 0),
                              ("Colours song (made-up link)", "https://example.com/colours", 1)):
            db.insert("materials", {"course_id": 1, "title": title, "url": url, "unit_id": units[u], "removed": 0,
                                    "created_at": now_utc(), "created_by": "Test Owner"})
        for title, ago, due, handed, score in (("Worksheet: greetings", 10, -5, True, 90),
                                               ("Colour the picture", 6, -1, True, None),
                                               ("Count to 20 (video)", 8, -2, False, None),
                                               ("My family poster", 1, 6, False, None)):
            db.insert("tasks", {"course_id": 1, "title": title, "details": "What to do (made-up).",
                                "due_date": (date.today() + timedelta(days=due)).isoformat(),
                                "given_on": (date.today() - timedelta(days=ago)).isoformat(), "given_by": "Test Tutor A",
                                "done_at": now_utc() if handed else None, "work_url": "https://example.com/work" if handed else None,
                                "score": score, "feedback": "Very good (made-up)" if score else None, "removed": 0})
        # 0.14: made-up export and import log entries with change notes (no real files)
        import json
        changes = [{"section": "Students and courses", "item": "Test Student One (Test Tutor A)", "kind": "changed",
                    "changes": [["price", 60000, 65000], ["note", None, "Exam in December (made-up)"]]},
                   {"section": "Students and courses", "item": "New Student (Test Tutor B)", "kind": "added",
                    "changes": [["class_type", None, "Private"], ["price_currency", None, "NTD"]]},
                   {"section": "Operating expenses", "item": "expense #3", "kind": "removed", "changes": []},
                   {"section": "Bank balances", "item": "Capycourse IDR (test account 1)", "kind": "changed",
                    "changes": [["balance", 3450000, 3520000]]}]
        db.insert("export_log", {"made_at": now_utc(), "made_by": "Test Owner", "practice": 0, "size": 3600000,
                                 "file": "exports/capycourse_export_2026-11-27_090000.xlsx", "note": "[]",
                                 "snapshot": "{}"})
        db.insert("export_log", {"made_at": now_utc(), "made_by": "update_excel.bat", "practice": 0, "size": 3650000,
                                 "file": "exports/capycourse_export_2026-11-28_090000.xlsx", "previous_id": 1,
                                 "note": json.dumps(changes), "snapshot": "{}"})
        db.insert("import_log", {"at": now_utc(), "who": "Test Owner", "file": "source/capycourse_source_2026-11-28.xlsx",
                                 "note": json.dumps(changes[:2]), "counts": "{}"})
        db.commit()


def main(out):
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)        # no request log lines
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="capy-shots-")
    app = create_app({"SQLITE_PATH": os.path.join(tmp, "shots.sqlite3"), "TESTING": True,
                      "UPLOAD_DIR": os.path.join(tmp, "uploads"), "EXCEL_DIR": os.path.join(tmp, "excel")})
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
                    page.screenshot(path=os.path.join(out, f"{device}_{theme}_login.png"), full_page=True)
                    page.fill("#login", "owner@example.com")
                    page.fill("#password", "screens123")
                    page.click("button[type=submit]")
                    page.wait_for_url(BASE + "/")
                    for name, path in PAGES:
                        page.goto(BASE + path)
                        page.screenshot(path=os.path.join(out, f"{device}_{theme}_{name}.png"), full_page=True)
                    if device == "pc" and theme == "light":            # the monthly report as it prints (A4)
                        page.goto(BASE + "/students/4/report?lang=id")
                        page.emulate_media(media="print")
                        page.screenshot(path=os.path.join(out, "print_monthly_report_id.png"), full_page=True)
                        page.pdf(path=os.path.join(out, "print_monthly_report_id.pdf"), format="A4")
                        page.emulate_media(media="screen")
                    page.goto(BASE + "/tutor-pay")                         # the month chooser, open
                    page.click("details.month-picker > summary")
                    page.screenshot(path=os.path.join(out, f"{device}_{theme}_month_picker.png"), full_page=False)
                    ctx.close()
                    # the same as a student
                    ctx = browser.new_context(viewport=size, color_scheme=theme, device_scale_factor=1)
                    page = ctx.new_page()
                    page.goto(BASE + "/login")
                    page.fill("#login", "TESTSTU0")
                    page.fill("#password", "screens123")
                    page.click("button[type=submit]")
                    page.wait_for_url(BASE + "/")
                    for name, path in STUDENT_PAGES:
                        page.goto(BASE + path)
                        page.screenshot(path=os.path.join(out, f"{device}_{theme}_{name}.png"), full_page=True)
                    ctx.close()
                    # the same as a tutor (their own pay, a student's page without prices)
                    ctx = browser.new_context(viewport=size, color_scheme=theme, device_scale_factor=1)
                    page = ctx.new_page()
                    page.goto(BASE + "/login")
                    page.fill("#login", "TESTTUT0")
                    page.fill("#password", "screens123")
                    page.click("button[type=submit]")
                    page.wait_for_url(BASE + "/")
                    for name, path in TUTOR_PAGES:
                        page.goto(BASE + path)
                        page.screenshot(path=os.path.join(out, f"{device}_{theme}_{name}.png"), full_page=True)
                    if device == "pc" and theme == "light":            # the slip as it prints (A4)
                        page.goto(BASE + f"/tutor-pay/1/{MONTH}/slip?lang=id")
                        page.emulate_media(media="print")
                        page.screenshot(path=os.path.join(out, "print_slip_id.png"), full_page=True)
                        page.pdf(path=os.path.join(out, "print_slip_id.pdf"), format="A4") \
                            if hasattr(page, "pdf") else None
                    ctx.close()
            browser.close()
    finally:
        server.shutdown()
    print("screenshots in", out)


if __name__ == "__main__":
    main(sys.argv[1])
