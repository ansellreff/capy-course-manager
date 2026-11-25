@CLAUDE-Ansell.md

# This project

## Goal

Capy Course Manager: tutors, students, schedule, attendance, invoices with payment proof and tutors' pay for Capy
Course, in the browser (phone + PC), for the admin tutor, tutors and students/parents. Brief: `docs/BRIEF.md`
(approved 25 Nov 2026). Plan and status: `PROJECT-PLAN.md`, `docs/milestones/`.

## Folders

`capy/` the Flask app (one stylesheet `static/app.css`, texts `i18n/en.json` + `id.json` with the same keys) ·
`tests/` · `scripts/` · `docs/` · `data/` local SQLite (private) · `materials/` private captures · `.tools/`
portable git, pip cache, private-words list · `.venv/` Python 3.12 libraries.
Local app: `start.bat` → http://127.0.0.1:5055. Release: `release.bat` (tests, `scripts/check_private.py`, push).

## Special rules

- `D:\Claude Project\Financial Plan Automation`: **read only**, and only its CapyCourse part (lesson, price,
  admin fee, payroll rules). Never change that project or its Excel file from here.
- The reference site damping.asia: same kind of features, never its name, look, texts or images. Visit it only
  with the owner's OK, through the separate study window (`scripts/study/`), slowly, demo account only.
- `materials/` holds private captures and the owner's files: never committed, uploaded or quoted with names.
- Real CapyCourse data may be used in the app (owner, 25 Nov 2026); it stays in the app's database only. Tests and
  screenshots use made-up data.
- The app only lets people type what the Excel lets people type; automatic columns are worked out with the same
  rules (`docs/capycourse-excel-study.md`, `capy/money.py` `terms()`).
- Vercel stays on the free Hobby plan while use is not commercial (owner, 25 Nov 2026).
