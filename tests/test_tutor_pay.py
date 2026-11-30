"""Tutors' pay (milestone 4): the Excel rules, the import of the Excel's pay rows with its check, bonus /
correction / salary payment with preview -> save -> undo, the slip in two languages, who sees what, and the
updated Excel copy (all with MADE-UP data)."""
import os
import re
from io import BytesIO

from openpyxl import load_workbook

from capy import schedule
from capy.db import get_db
from capy.excel_export import LESSONS, export, verify
from capy.tutor_pay import Rules
from conftest import keep_csrf, post
from test_app import add, add_student, add_tutor, last_id, sign_in_with_code
from test_excel_export import workbook


def today() -> str:
    return schedule.today_in("+7").isoformat()


def a_lesson(admin, tutor_id=None, **student):
    """A tutor (unless given), a student of theirs and one lesson today reported Present."""
    tid = tutor_id or add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid, **student)
    r = add(admin, "lesson", {"student_id": str(cid), "tutor_id": "", "day": today(), "start_time": "08:00",
                              "minutes": "60", "tz": "+7", "status": "scheduled", "price": "", "note": ""})
    lid = last_id(r)
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "x"}, row_id=lid)
    return tid, pid, cid, lid


def import_bytes(admin, data: bytes):
    page = post(admin, "/data/import", {"workbook": (BytesIO(data), "copy.xlsx")}, content_type="multipart/form-data")
    payload = re.search(rb'name="payload" value="([^"]+)"', page.data).group(1).decode()
    post(admin, "/data/import/save", {"payload": payload})
    return page


def changed_workbook(**cells) -> bytes:
    """The made-up workbook with some cells changed ({"SHEET!A1": value})."""
    wb = load_workbook(BytesIO(workbook()))
    for ref, value in cells.items():
        sheet, cell = ref.split("!")
        wb[sheet][cell] = value
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


# ---------------------------------------------------------------- the rules (like RECORDS L and P)

def test_the_pay_of_a_row_follows_the_excel_rules():
    rules = Rules(tutors={"tina": {"admin_fee_free": 0, "courses": ["English"]}},
                  students={("tina", "ayu"): {"subject": None, "class_type": "Private", "price": None,
                                              "admin_fee": None}},
                  rates={("English", "Private"): (45000, 5000)}, default_admin=5000, idr_per_ntd=500.0,
                  ntd_accounts=["NTD account"])
    pay = lambda *a: rules.row("Tina", *a)["pay"]
    assert pay("Lesson", "Ayu", None, None, None, None) == 40000            # blank sessions = 1
    assert pay("", "Ayu", 2, None, None, None) == 80000                      # blank kind = Lesson
    assert pay("lesson", "AYU", None, None, None, None) == 40000             # names and kinds without capitals
    assert pay("Lesson", "Ayu", None, 50000, None, None) == 45000            # a price typed on the row wins
    assert pay("Lesson", "Ayu", None, None, 30000, None) == 30000            # a typed teacher's pay wins
    assert pay("Bonus", None, None, None, None, None) == 0                   # a bonus counts only its amount
    assert pay("Bonus", None, None, None, 100000, None) == 100000
    assert rules.row("Tina", "Correction", None, None, None, None, None)["sessions"] == 0
    assert pay("Correction", "Ayu", -1, None, None, None) == -40000
    assert pay("Lesson", "Somebody else", None, None, None, None) == 0       # not tagged to this tutor
    assert pay("Lesson", "Ayu", None, 400, None, "NTD account") == 400 * 500 - 5000   # NTD account: times the rate


# ---------------------------------------------------------------- the import of the Excel's pay rows

def test_the_import_reads_the_pay_rows_and_checks_them_against_the_excel(admin, app):
    page = import_bytes(admin, workbook())
    assert b"the same as your Excel" in page.data                           # check: OK
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM pay_records WHERE source = 'excel'") == 1
        assert db.value("SELECT COUNT(*) FROM salary_payments WHERE source = 'excel'") == 1
        tina = db.value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Tina'")
    month = admin.get(f"/tutor-pay/{tina}/2026-10").data
    assert b"Ayu" in month and b"Rp 55,000" in month and b"badge-salary-paid" in month
    assert b'Slip no. <span class="code">CC-2026-10-TINA</span>' in month           # 0.16: like RECORDS Z / SLIP B5
    again = import_bytes(admin, workbook())                                  # the same file: nothing new
    assert b"0 new" in again.data
    with app.app_context():
        assert get_db().value("SELECT COUNT(*) FROM pay_records WHERE source = 'excel'") == 1
    import_bytes(admin, changed_workbook(**{"CAPYCOURSE LESSONS!B6": None, "CAPYCOURSE LESSONS!C6": None,
                                            "CAPYCOURSE LESSONS!I6": None}))   # the row was deleted in the Excel
    with app.app_context():
        assert get_db().value("SELECT COUNT(*) FROM pay_records WHERE source = 'excel'") == 0


def test_the_import_says_where_the_app_and_the_excel_differ(admin):
    page = post(admin, "/data/import", {"workbook": (BytesIO(changed_workbook(**{"CAPYCOURSE RECORDS!AQ6": 50000})),
                                                     "copy.xlsx")}, content_type="multipart/form-data")
    assert b"The check found 1 months" in page.data and b"2026-10" in page.data


# ---------------------------------------------------------------- bonus, correction, salary payment

def test_bonus_correction_and_salary_payment_with_preview_and_undo(admin, app):
    tid, pid, cid, lid = a_lesson(admin)
    month = today()[:7]
    assert b"Rp 40,000" in admin.get(f"/tutor-pay/{tid}/{month}").data       # 1 session x (45,000 - 5,000)
    add(admin, "bonus", {"tutor_id": str(tid), "day": today(), "pay": "100000", "note": "Onboarding bonus"})
    bad = post(admin, "/edit/correction/new", {"tutor_id": str(tid), "day": today(), "note": "x", "step": "preview"})
    assert b"has-error" in bad.data                                           # neither sessions nor an amount
    add(admin, "correction", {"tutor_id": str(tid), "day": today(), "student_id": str(cid), "sessions": "-1",
                              "pay": "", "note": "One session too many"})
    page = admin.get(f"/tutor-pay/{tid}/{month}").data
    assert b"Rp 100,000" in page and b"Onboarding bonus" in page              # 40,000 + 100,000 - 40,000
    form = admin.get(f"/edit/salary/new?tutor={tid}&month={month}").data
    assert b'value="100000"' in form                                          # still to pay, written in the box
    add(admin, "salary", {"tutor_id": str(tid), "month": month, "paid_on": today(), "amount": "100000",
                          "paid_from": "", "note": ""})
    page = admin.get(f"/tutor-pay/{tid}/{month}").data
    assert b"badge-salary-paid" in page
    assert b"badge-salary-paid" in admin.get(f"/tutor-pay?month={month}").data
    log_id = int(re.search(rb"/undo/(\d+)", page).group(1))
    post(admin, f"/undo/{log_id}")
    assert b"badge-salary-unpaid" in admin.get(f"/tutor-pay/{tid}/{month}").data


def test_the_salary_slip_in_both_languages(admin):
    tid, *_ = a_lesson(admin)
    month = today()[:7]
    ind = admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=id").data.decode()
    assert "SLIP GAJI TUTOR" in ind and "Belum dibayar" in ind and "Student A" in ind and "Hormat kami" in ind
    eng = admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=en").data.decode()
    assert "TUTOR SALARY SLIP" in eng and "Not paid yet" in eng and "Kind regards" in eng
    add(admin, "salary", {"tutor_id": str(tid), "month": month, "paid_on": today(), "amount": "40000",
                          "paid_from": "", "note": ""})
    assert "LUNAS" in admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=id").data.decode()
    assert admin.get(f"/tutor-pay/{tid}/{month}/slip?lang=xx").status_code == 200     # unknown: the reader's own


# ---------------------------------------------------------------- who sees what (owner, Q2a)

def test_a_tutor_sees_only_their_own_pay_without_the_admin_notes(admin, client, app):
    other = add_tutor(admin, name="Tutor Two", email="two@example.com")
    tid, *_ = a_lesson(admin)
    month = today()[:7]
    add(admin, "account", {"name": "Owner Private Account", "bank": "BCA", "account_number": "999", "holder": "O",
                           "currency": "IDR", "show_students": "1", "note": ""})
    add(admin, "salary", {"tutor_id": str(tid), "month": month, "paid_on": today(), "amount": "10000",
                          "paid_from": "Owner Private Account", "note": "secret admin note"})
    add(admin, "bonus", {"tutor_id": str(other), "day": today(), "pay": "5000", "note": "x"})
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    mine = client.get(f"/tutor-pay/{tid}/{month}")
    assert mine.status_code == 200 and b"Rp 10,000" in mine.data
    assert b"Owner Private Account" not in mine.data and b"secret admin note" not in mine.data
    assert b"/edit/bonus" not in mine.data and b"/edit/salary" not in mine.data
    assert client.get("/my-pay").status_code == 200
    assert client.get(f"/tutor-pay/{tid}/{month}/slip").status_code == 200
    for url in (f"/tutor-pay/{other}/{month}", f"/tutor-pay/{other}/{month}/slip", "/tutor-pay",
                "/edit/bonus/new", "/edit/correction/new", "/edit/salary/new", "/payments", "/tutors", "/settings",
                "/data/", "/rates"):
        assert client.get(url).status_code == 403, url


def test_a_tutor_sees_their_fee_but_not_the_price_or_private_details(admin, client, app):
    tid, pid, cid, lid = a_lesson(admin)
    add(admin, "student", {"name": "Student A", "address": "Jalan Rahasia 1", "birth_date": "1 Jan 2010",
                           "note": "private note", "phone": "0812"}, row_id=pid)
    sign_in_with_code(admin, client, f"/tutors/{tid}", "tutorpass1")
    page = client.get(f"/students/{pid}").data
    assert b"Rp 40,000" in page and b"0812" in page                          # their fee, and how to reach them
    for private in (b"Rp 45,000", b"Jalan Rahasia", b"private note", b"2010"):
        assert private not in page, private
    assert b"Rp 45,000" not in client.get("/students").data
    lesson = client.get(f"/lessons/{lid}").data
    assert b"Rp 40,000" in lesson and b"Rp 45,000" not in lesson


def test_a_student_sees_no_pay_pages(admin, client, app):
    tid, pid, *_ = a_lesson(admin)
    month = today()[:7]
    sign_in_with_code(admin, client, f"/students/{pid}", "studentpass1")
    for url in ("/tutor-pay", "/my-pay", f"/tutor-pay/{tid}/{month}", f"/tutor-pay/{tid}/{month}/slip",
                "/students", "/schedule", "/edit/salary/new"):
        assert client.get(url).status_code == 403, url


# ---------------------------------------------------------------- the updated Excel copy

def test_bonus_and_salary_payment_reach_the_excel_copy_once(admin, app, tmp_path):
    import_bytes(admin, workbook())
    with app.app_context():
        tina = get_db().value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Tina'")
    add(admin, "bonus", {"tutor_id": str(tina), "day": "2026-10-15", "pay": "100000", "note": "Onboarding bonus"})
    add(admin, "salary", {"tutor_id": str(tina), "month": "2026-10", "paid_on": "2026-10-31", "amount": "100000",
                          "paid_from": "", "note": "bonus paid"})
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first = str(tmp_path / "first.xlsx")
        report = export(db, source, first)
        assert report["pay_added"] == 1 and report["salary_added"] == 1 and report["slip_language"] > 0
        assert verify(db, first, source) == []
        second = str(tmp_path / "second.xlsx")
        report = export(db, first, second)                                   # a copy as the source: nothing twice
        assert report["pay_added"] == 0 and report["salary_added"] == 0
        assert verify(db, second, first) == []
    wb = load_workbook(second)
    ls, rs, sl = wb[LESSONS], wb["CAPYCOURSE RECORDS"], wb["CAPYCOURSE SLIP"]
    assert ls["D7"].value == "Bonus" and ls["G7"].value == 100000 and ls["I7"].value == "Onboarding bonus"
    assert ls["L7"].value.startswith("App · Owner · pay #")
    assert rs["U7"].value == "Tina" and rs["V7"].value == "Oct" and rs["X7"].value == 100000
    assert rs["AE7"].value.startswith("App · Owner · salary #") and rs["U6"].value == "Tina"     # the old row stays
    assert str(rs["AE8"].value).startswith("=IF(")                            # the next default formula stays
    assert sl["H7"].value == "Bahasa Indonesia" and 'IF($H$7="English"' in sl["B2"].value
    assert sl["B52"].value.count("AC$18") == 1 and sl["H3"].value == "Tina"
    assert wb["CAPYCOURSE SETUP"]["AB18"].value == "Slip footer (English)"
    page = post(admin, "/data/import", {"workbook": (open(second, "rb"), "copy.xlsx")},
                content_type="multipart/form-data")
    assert b"were written by the app itself" in page.data                    # read again: skipped, not doubled


def with_slip_number_column() -> bytes:
    """The made-up workbook with RECORDS' "Slip number" column right after Paid from (owner, 30 Nov 2026): Note and
    the automatic columns one place to the right (into the empty separator AF), the summary (AG) where it was."""
    wb = load_workbook(BytesIO(workbook()))
    rs = wb["CAPYCOURSE RECORDS"]
    rs.move_range("Z1:AE1005", cols=1, translate=True)
    rs["Z5"] = "Slip number (automatic)"
    rs["Z6"] = '=IF(U6="","","CC-2026-10-"&UPPER(U6))'
    rs["AA5"], rs["AF5"], rs["AA6"] = "Note", "Entered by", "first transfer"
    out = BytesIO()
    wb.save(out)                                                             # a made-up test workbook only
    return out.getvalue()


def test_salary_payments_with_the_slip_number_column(admin, app, tmp_path):
    page = import_bytes(admin, with_slip_number_column())
    assert b"the same as your Excel" in page.data
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM salary_payments WHERE source = 'excel'") == 1
        assert db.value("SELECT note FROM salary_payments WHERE source = 'excel'") == "first transfer"  # Note from AA
        tina = db.value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Tina'")
    add(admin, "salary", {"tutor_id": str(tina), "month": "2026-10", "paid_on": "2026-10-31", "amount": "100000",
                          "paid_from": "", "note": "second transfer"})
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[-1])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        assert export(db, source, first)["salary_added"] == 1
        assert verify(db, first, source) == []
        assert export(db, first, second)["salary_added"] == 0              # a copy of a copy: not twice
        assert verify(db, second, first) == []
    rs = load_workbook(first)["CAPYCOURSE RECORDS"]
    assert rs["U7"].value == "Tina" and rs["AA7"].value == "second transfer"          # Note in AA
    assert rs["AF7"].value.startswith("App · Owner · salary #")                        # Entered by in AF
    assert rs["Z6"].value.startswith("=IF(") and rs["Z7"].value is None                # the slip column untouched
    again = import_bytes(admin, open(first, "rb").read())
    assert b"were written by the app itself" in again.data                             # read again: not doubled


def test_the_copys_money_check_allows_only_for_the_rate_of_a_recent_day(admin, app, tmp_path):
    """0.16 (found 30 Nov 2026): a month figure of CAPY FINANCE worked out yesterday, at yesterday's NT$ rate, is
    right (Excel works it out again on opening); a difference no recent rate explains is still a problem."""
    from datetime import datetime, timedelta, timezone
    import_bytes(admin, workbook())
    today = datetime.now(timezone.utc).date()
    with app.app_context():
        db = get_db()
        db.run("INSERT INTO rates (day, idr_per_ntd, fetched_at, source) VALUES (?, '500.0000', ?, 'test')",
               today.isoformat(), today.isoformat())
        db.commit()
        tina = db.value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Tina'")
    _pid, cid = add_student(admin, name="Made-up NTD student", tutor_id=tina, price_currency="NTD", price="400",
                            admin_fee="30")
    r = add(admin, "lesson", {"student_id": str(cid), "tutor_id": "", "day": "2026-10-20", "start_time": "08:00",
                              "minutes": "60", "tz": "+7", "status": "scheduled", "price": "", "note": ""})
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "x"}, row_id=last_id(r))
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[-1])
        first = str(tmp_path / "first.xlsx")
        export(db, source, first)
        assert verify(db, first, source) == []                                  # worked out at 500 today
        db.run("UPDATE rates SET idr_per_ntd = '510.0000' WHERE day = ?", today.isoformat())     # the next day
        db.run("INSERT INTO rates (day, idr_per_ntd, fetched_at, source) VALUES (?, '500.0000', ?, 'test')",
               (today - timedelta(days=1)).isoformat(), today.isoformat())
        db.commit()
        assert verify(db, first, source) == []                                  # yesterday's rate explains it
        db.run("DELETE FROM rates WHERE day = ?", (today - timedelta(days=1)).isoformat())
        db.commit()
        problems = verify(db, first, source)                                    # no recent rate explains it
        assert any(p.startswith("CAPY FINANCE") and "differs from the app" in p for p in problems), problems
