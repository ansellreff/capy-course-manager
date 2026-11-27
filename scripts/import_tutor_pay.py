"""Read the tutors' pay of this year from the newest workbook in excel/source/ into the app (milestone 4, owner Q1a):
every row of the tutor areas and the salary payments, typed columns only. Only the PAY part of the import runs, so
tutors, students and settings changed in the app since are not touched. A checkpoint is made first. Prints counts
only (no names, no amounts). Usage: .venv\\Scripts\\python.exe scripts\\import_tutor_pay.py"""
import os
import sys
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
warnings.filterwarnings("ignore", category=UserWarning)

from capy import create_app, schedule  # noqa: E402
from capy.backup import make_checkpoint  # noqa: E402
from capy.db import get_db, now_utc  # noqa: E402
from capy.excel_export import newest  # noqa: E402
from capy.importer import apply_pay, check_pay, pay_plan, read_workbook  # noqa: E402
from capy.practice import add_practice_pay  # noqa: E402


def main():
    source = newest(os.path.join(ROOT, "excel", "source"))
    if not source:
        print("No workbook in excel/source/.")
        return 1
    app = create_app()
    with app.app_context():
        db = get_db()
        data = read_workbook(source)
        differences = check_pay(data)
        print(f"Check against the Excel's own summary: {'OK' if not differences else f'{len(differences)} months differ'}")
        plan = pay_plan(db, data)
        print("Plan:", plan["rows"], plan["salary"], f"unknown tutors: {len(plan['unknown_tutors'])}")
        cid = make_checkpoint(db, "Before importing the tutors' pay from the Excel")
        print(f"Checkpoint #{cid} made.")
        known = {r["name"].casefold(): r["id"] for r in db.all("SELECT t.id, u.name FROM tutors t "
                                                               "JOIN users u ON u.id = t.user_id")}
        n = apply_pay(db, data, known)
        added = add_practice_pay(db, schedule.today_in("+7"))
        admin = db.one("SELECT * FROM users WHERE role = 'admin' ORDER BY id LIMIT 1")
        db.insert("change_log", {"at": now_utc(), "user_id": admin["id"], "who": f"{admin['name']} (by Claude)",
                                 "entity": "import", "action": "import_pay", "after": str(n)})
        db.commit()
        print(f"Imported: {n['rows']} pay rows, {n['salary']} salary payments; practice pay rows added: {added}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
