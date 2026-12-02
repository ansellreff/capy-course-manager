@CLAUDE-Ansell.md

# This project

## Goal

Capy Course Manager: tutors, students, schedule, attendance, invoices with payment proof and tutors' pay for Capy
Course, in the browser (phone + PC), for the admin tutor, tutors and students/parents. Brief: `docs/BRIEF.md`
(approved 25 Nov 2026). Plan and status: `PROJECT_PLAN.md`, `docs/milestones/`.

## Folders

`capy/` the Flask app (one stylesheet `static/app.css`, texts `i18n/en.json` + `id.json` with the same keys) ·
`tests/` · `scripts/` · `docs/` (`studies/`, `milestones/`, `archive/`) · `data/` local SQLite (private) ·
`excel/source/` the owner's workbook copy, `excel/exports/` the updated copies (both private) · `materials/` private
captures · `.tools/` portable git, pip cache, private-words list · `.venv/` Python 3.12 libraries.
File names follow chapter 14 of `CLAUDE-Ansell.md` (this project's copy is version 2.4; the master is updated by
the owner, project by project: never change other projects from here).
Local app: `start.bat` → http://127.0.0.1:5055. Release: `release.bat` (tests, `scripts/check_private.py`, push).

## Special rules

- `D:\Claude Project\Financial Plan Automation`: **read only**, and only its CapyCourse part (lesson, price,
  admin fee, payroll rules). Never change that project or its Excel file from here.
- The reference site damping.asia: same kind of features, never its name, look, texts or images. Visit it only
  with the owner's OK, slowly, demo account only. The study is finished: its window (`scripts/study/`) and captures
  (`materials/reference/`) were removed on 28 Nov 2026 (owner); a new visit needs a new plan approved by the owner.
- `materials/` holds private captures and the owner's files: never committed, uploaded or quoted with names.
- Real CapyCourse data may be used in the app (owner, 25 Nov 2026); it stays in the app's database only. Tests and
  screenshots use made-up data.
- The app only lets people type what the Excel lets people type; automatic columns are worked out with the same
  rules (`docs/studies/CAPYCOURSE_EXCEL_STUDY.md`, `capy/money.py` `terms()`).
- Vercel stays on the free Hobby plan while use is not commercial (owner, 25 Nov 2026).
- **The Excel copy is never left behind** (owner, 26 + 27 Nov 2026): every improvement or change, not only typed data
  (e.g. the slip's language switch went into SLIP H7 too), also extends the updated Excel copy and its check (`capy/excel_export.py` `export()` / `verify()`, tests in
  `tests/test_excel_export.py`) in the same build, and `update_excel.bat` (`scripts/update_excel.py`) runs on the
  owner's copy at the end of every build and must say CHECK OK. The exported copy is kept in `excel/exports/`. Since
  0.17 (owner, 2 Dec 2026, restart) the app keeps ONE file in the owner's shared OneDrive folder up to date by itself
  through Microsoft Graph: `Capy Course Management Excel.xlsx` (`capy/onedrive.py` sign-in, `capy/onedrive_sync.py`:
  the same export + verify on a downloaded copy, uploaded only if nobody saved the file meanwhile; edits typed in the
  Excel pause the updates until imported; backups for Undo; never practice data; no preview, the owner's exception).
  That one file is the only owner workbook the app writes; the Financial Plan Automation files stay untouched. The
  sign-in, the folder link and the file are private settings (`onedrive_*`, never in backups, docs or GitHub). Never
  re-save a workbook with openpyxl (it drops the dropdowns): edit the file's inside, on a copy, never the source.
- No commits or pushes until the owner says the build is done (owner, 26 Nov 2026).
- Practice (made-up) data is marked (`users.is_practice`, `expenses.is_practice`); it never goes into the real Excel
  copy, only into the practice copy the owner chooses on the Data page (owner, 27 Nov 2026), and is removed only
  through Data → Remove practice data. Follow the reference's UI patterns (`docs/studies/REFERENCE_STUDY.md` §6) in
  our own look: examples in fields, switches, chips, lists with add / edit / remove, never "one per line" text boxes.
- **Finance terms** (owner, 27 Nov 2026): the Finance area and the Excel copy use finance terms (Revenue, Tutor fees,
  Gross profit, Operating expenses, Net income, Cash received, Outstanding / Receivables, Prepaid …); the owner's own
  RECORDS / SETUP / LESSONS words stay. The old → new words and each line's source: `docs/FINANCE_TERMS.md`; keep it
  current with every change to Finance or CAPY FINANCE (the owner will move the export into the Financial
  Management Excel of Financial Plan Automation later).
- **Excel exports: one file, one place** (owner, 27 Nov 2026, said twice): everything for Excel goes into the ONE updated
  Excel copy (new content = a formatted sheet in it, never a separate file), downloaded only on the Data page, only by
  the admin tutor. Never add an Excel / CSV download button anywhere else, and check every new feature for a second
  way to do the same job before showing it.
