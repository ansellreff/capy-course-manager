r"""Add the PRACTICE data (owner, 27 Nov 2026) to the app on this PC: made-up tutors and students, ~18 lessons in the
recent weeks, payment proofs in every state (to check, accepted, rejected, paid by hand, not paid / no show).
Every practice person is marked "Practice"; nothing of it goes into the Excel copy; Data → Remove practice data
deletes exactly it. A checkpoint is made first.

The proofs are made-up transfer receipts drawn by Microsoft Edge (headless, already in Windows) and clearly marked
"PRACTICE / LATIHAN". Two practice accounts get the password practice123 so you can sign in as them.
Usage: .venv\Scripts\python.exe scripts\add_practice_data.py"""
import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8")

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

from capy import create_app  # noqa: E402
from capy import storage  # noqa: E402
from capy.backup import make_checkpoint  # noqa: E402
from capy.db import get_db  # noqa: E402
from capy.practice import add_practice_data, add_practice_extras  # noqa: E402

RECEIPT = """<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;font-family:'Segoe UI',Arial,sans-serif;background:#eef2f7}}
.r{{width:360px;margin:0 auto;background:#fff;padding:28px 24px 34px;box-sizing:border-box;min-height:640px}}
.ok{{width:64px;height:64px;border-radius:50%;background:#1f9d55;color:#fff;font-size:40px;line-height:64px;
text-align:center;margin:8px auto 14px}}.t{{text-align:center;font-weight:700;font-size:20px;margin-bottom:4px}}
.s{{text-align:center;color:#667;font-size:13px;margin-bottom:22px}}.a{{text-align:center;font-size:30px;
font-weight:800;margin:6px 0 22px}}.l{{border-top:1px dashed #ccd;padding:11px 0;font-size:14px;color:#334}}
.p{{margin-top:26px;text-align:center;color:#b42335;font-weight:700;letter-spacing:.08em;border:2px solid #b42335;
padding:6px;border-radius:8px}}</style></head><body><div class="r"><div class="ok">✓</div>
<div class="t">Transfer berhasil / Transfer done</div><div class="s">{date}</div><div class="a">{amount}</div>
{lines}<div class="p">PRACTICE / LATIHAN · NOT A REAL PAYMENT</div></div></body></html>"""


def main():
    app = create_app({"TESTING": True})
    with app.app_context():                     # practice data already there: only what is new (0.10, 0.12)
        db = get_db()
        if db.value("SELECT COUNT(*) FROM users WHERE is_practice = 1"):
            from capy import schedule
            make_checkpoint(db, "Before adding practice reports, expenses, teaching hours and learning")
            added = add_practice_extras(db, schedule.today_in("+7"))
            db.commit()
            print("Practice data was already there; added:", added)
            return
    with sync_playwright() as p, app.app_context():
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=2)

        def proof_file(lines, pdf):
            amount = next((x.split(": ", 1)[1] for x in lines if x.startswith("Amount:")), "")
            day = next((x.split(": ", 1)[1] for x in lines if x.startswith("Date:")), "")
            body = "".join(f'<div class="l">{html.escape(x)}</div>' for x in lines
                           if not x.startswith(("Amount:", "Date:")))
            page.set_content(RECEIPT.format(date=html.escape(day), amount=html.escape(amount), lines=body))
            data = page.pdf(width="360px", height="640px", print_background=True) if pdf else \
                page.screenshot(full_page=True, type="jpeg", quality=80)
            return storage.save(data)

        db = get_db()
        make_checkpoint(db, "Before adding practice data")
        counts = add_practice_data(db, proof_file)
        browser.close()
        # two practice sign-ins, so the owner can see the student's and the tutor's side
        codes = {}
        for name in ("Practice Student Andi", "Practice Tutor Maya"):
            row = db.one("SELECT id, code FROM users WHERE name = ? AND is_practice = 1", name)
            db.update("users", row["id"], {"password_hash": generate_password_hash("practice123")})
            codes[name] = row["code"]
        db.commit()
    print("Added:", counts)
    for name, code in codes.items():
        print(f"Sign in as {name}: code {code}, password practice123")


if __name__ == "__main__":
    main()
