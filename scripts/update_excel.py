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
from capy.excel_export import export, keep_only, newest, verify  # noqa: E402


def main() -> int:
    source = newest(os.path.join(ROOT, "excel", "source"))
    if not source:
        print("No workbook in excel\\source\\ yet: import your CapyCourse Excel file first (Data page).")
        return 1
    out = os.path.join(ROOT, "excel", "exports", f"capycourse_export_{datetime.now():%Y-%m-%d_%H%M}.xlsx")
    app = create_app({"TESTING": True})                  # TESTING: no exchange-rate fetch needed here
    with app.app_context():
        db = get_db()
        report = export(db, source, out)
        problems = verify(db, out, source)
    print("Source:", os.path.basename(source))
    print("Copy:  ", os.path.relpath(out, ROOT))
    for key, value in report.items():
        if key not in ("path", "warnings"):
            print(f"  {key.replace('_', ' ')}: {value}")
    for w in report["warnings"]:
        print("  WARNING:", w)
    if problems:
        print(f"CHECK FAILED: {len(problems)} problem(s)")
        for p in problems[:50]:
            print("  -", p)
        return 1
    print("CHECK OK: the copy matches the app; dropdowns, formulas and the other sheets are unchanged.")
    removed = keep_only(out)                         # only the final copy stays (owner, 27 Nov 2026)
    if removed:
        print(f"Older copies removed: {removed} (only the newest stays in excel\\exports\\).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
