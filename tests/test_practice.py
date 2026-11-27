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
        assert practice_counts(db) == {"people": 0, "lessons": 0, "payments": 0}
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
