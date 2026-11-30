"""Practice data: made-up people and payments for testing, never in the Excel copy, removed in one step."""
import os

from capy import storage
from capy.db import get_db
from capy.practice import add_practice_data, practice_counts
from conftest import post
from test_app import add, add_student, add_tutor
from test_payments import ACCOUNT

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def fake_proof(lines, pdf):
    return storage.save(b"%PDF-1.4 practice" if pdf else PNG)


def add_practice(app):
    with app.app_context():
        return add_practice_data(get_db(), fake_proof)


def test_practice_data_has_every_payment_state(admin, app):
    add(admin, "account", ACCOUNT)
    n = add_practice(app)
    assert n == {"tutors": 2, "students": 6, "courses": 7, "lessons": 18, "payments": 12}
    with app.app_context():
        db = get_db()
        states = {r["status"]: r["n"] for r in db.all("SELECT status, COUNT(*) AS n FROM payments GROUP BY status")}
    assert states == {"confirmed": 8, "pending": 3, "rejected": 1}
    page = admin.get("/payments").data
    assert b"Practice Student Bella" in page and page.count(b"Accept payment") == 3
    assert "No show · not paid".encode() in admin.get("/schedule?week=" + _week_of(app, "Dimas", -9)).data
    assert b"Practice" in admin.get("/students").data


def _week_of(app, short, offset):
    from datetime import timedelta
    from capy import schedule
    return (schedule.today_in("+7") + timedelta(days=offset)).isoformat()


def test_practice_data_never_reaches_the_excel_copy(admin, app, tmp_path):
    from test_excel_export import import_it
    from capy.excel_export import app_data
    import_it(admin)
    add_practice(app)
    with app.app_context():
        data = app_data(get_db())
    assert not any("Practice" in t["name"] for t in data["tutors"])
    assert not any("Practice" in c["name"] for c in data["courses"])
    assert not any("Practice" in (les["student_name"] or "") for les in data["lessons"])


def test_remove_practice_data_removes_exactly_it(admin, app):
    tid = add_tutor(admin)
    pid, cid = add_student(admin, tutor_id=tid)
    add_practice(app)
    with app.app_context():
        files = [r["file"] for r in get_db().all("SELECT file FROM payments")]
    assert post(admin, "/data/practice/remove", {}).status_code == 200            # first the confirm page
    post(admin, "/data/practice/remove", {"confirm": "yes"})
    with app.app_context():
        db = get_db()
        assert practice_counts(db) == {"people": 0, "lessons": 0, "payments": 0, "expenses": 0}
        assert db.value("SELECT COUNT(*) FROM teaching_hours") == 0
        assert db.value("SELECT COUNT(*) FROM users WHERE id = ?", pid) == 1          # the real ones stay
        assert db.value("SELECT COUNT(*) FROM tutors WHERE id = ?", tid) == 1
        assert not any(os.path.exists(storage.path(f)) for f in files)
    assert b"Before removing practice data" in admin.get("/data/").data


def test_the_excel_copy_has_the_payment_accounts(admin, app, tmp_path):
    from openpyxl import load_workbook
    from test_excel_export import import_it
    from capy.excel_export import SETUP, export, verify
    import_it(admin)
    add(admin, "account", ACCOUNT)
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, os.listdir(src_dir)[0])
        out = str(tmp_path / "copy.xlsx")
        export(db, source, out)
        assert verify(db, out, source) == []
    ws = load_workbook(out)[SETUP]
    assert ws["AV5"].value.startswith("Payment account") and ws["AX6"].value == "0012345678"


def test_practice_lesson_reports_expenses_and_teaching_hours(admin, app, tmp_path):
    """0.10 (owner): made-up reports, expenses and teaching hours to review the new features; never in the Excel."""
    from test_excel_export import import_it
    from capy.excel_export import export, verify
    import_it(admin)
    add(admin, "account", ACCOUNT)
    add(admin, "expense", {"day": "2026-11-02", "category": "Rent", "what": "Real rent", "amount": "100000",
                           "paid_from": "", "note": ""})
    add_practice(app)
    with app.app_context():
        db = get_db()
        reports = db.all("SELECT topic, homework, notes, report_shared_at FROM lessons WHERE attendance = 'present' "
                         "AND topic IS NOT NULL")
        assert len(reports) >= 6 and all(r["homework"] for r in reports)
        assert sum(1 for r in reports if r["report_shared_at"]) == 1
        assert db.value("SELECT COUNT(*) FROM expenses WHERE is_practice = 1") >= 6
        assert db.value("SELECT COUNT(*) FROM teaching_hours") == 7
        from capy.practice import add_practice_extras
        from capy import schedule
        assert add_practice_extras(db, schedule.today_in("+7"))["expenses"] == 0      # once only
    with app.app_context():                    # the month of the practice rent (2 days back: on the 1st, last month)
        rent_month = get_db().value("SELECT day FROM expenses WHERE what = 'Room rent (practice)'")[:7]
    page = admin.get(f"/money/expenses?period={rent_month}").data.decode()
    assert "Room rent (practice)" in page and "Practice (made-up) expenses are included" in page
    assert "Practice Tutor Maya" in admin.get("/schedule/free").data.decode()
    with app.app_context():                                       # the Excel copy: only the real expense
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        out = str(tmp_path / "copy.xlsx")
        export(db, source, out)
        assert verify(db, out, source) == []
    from openpyxl import load_workbook
    ws = load_workbook(out)["CAPY EXPENSES"]
    whats = [ws.cell(r, 3).value for r in range(5, 20) if ws.cell(r, 3).value]
    assert whats == ["Real rent"]
