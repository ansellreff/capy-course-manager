r"""Make the updated Excel copy from the app's data and check it (run at the end of every build).

Source: the newest workbook in excel\source\ (never changed). Copy: excel\exports\capycourse_export_<date>_<time>.xlsx.
Prints what was written and the check's result (counts and cell references, never names). Exit code 1 = a problem.
Usage: .venv\Scripts\python.exe scripts\update_excel.py      (or double-click update_excel.bat)"""
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8")

from capy import create_app  # noqa: E402
from capy.db import get_db  # noqa: E402
from capy.change_notes import log_export, summary  # noqa: E402
from capy.excel_export import export, newest, verify  # noqa: E402


def main() -> int:
    source = newest(os.path.join(ROOT, "excel", "source"))
    if not source:
        print("No workbook in excel\\source\\ yet: import your CapyCourse Excel file first (Data page).")
        return 1
    from capy.data import unique_path
    os.makedirs(os.path.join(ROOT, "excel", "exports"), exist_ok=True)
    out = unique_path(os.path.join(ROOT, "excel", "exports"), f"capycourse_export_{datetime.now():%Y-%m-%d_%H%M%S}")
    app = create_app({"TESTING": True})                  # TESTING: no exchange-rate fetch needed here
    with app.app_context():
        db = get_db()
        report = export(db, source, out)
        problems = verify(db, out, source)
        if not problems:                             # 0.14: kept and logged with its change note (Data page)
            eid = log_export(db, out, os.path.join(ROOT, "excel"), report["note"], "update_excel.bat")
    print("Source:", os.path.basename(source))
    print("Copy:  ", os.path.relpath(out, ROOT))
    for key, value in report.items():
        if key not in ("path", "warnings", "note"):
            print(f"  {key.replace('_', ' ')}: {value}")
    for w in report["warnings"]:
        print("  WARNING:", w)
    if problems:
        print(f"CHECK FAILED: {len(problems)} problem(s)")
        for p in problems[:50]:
            print("  -", p)
        return 1
    print("CHECK OK: the copy matches the app; dropdowns, formulas and the other sheets are unchanged.")
    n = summary(report["note"]["entries"])
    prev = report["note"]["previous"]
    print(f"Export log: #{eid}; " + (f"compared with #{prev['id']}: {n['added']} new, {n['changed']} changed, "
                                     f"{n['removed']} removed" if prev else "the first export with a change note")
          + ". Older copies are kept: delete the ones you don't need on the Data page.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
