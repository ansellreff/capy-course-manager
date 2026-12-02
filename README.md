# Capy Course Manager

**School management for Capy Course**: tutors, students, schedules, attendance, payments, tutors' pay, finance and
learning in one bilingual web app (English / Indonesian), kept in step with the school's CapyCourse Excel workbook.

**Version 0.17** · Python 3.12 · Flask · SQLite / PostgreSQL · runs locally; online hosting is planned (free tier)

---

## Contents

- [Overview](#overview)
- [Features](#features)
- [Excel integration](#excel-integration)
- [Roles and access](#roles-and-access)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Everyday commands](#everyday-commands)
- [Project structure](#project-structure)
- [Testing and quality](#testing-and-quality)
- [Data and privacy](#data-and-privacy)
- [Documentation](#documentation)
- [Status and roadmap](#status-and-roadmap)
- [Third-party licences](#third-party-licences)

## Overview

Capy Course Manager runs the day-to-day work of a language school with an admin tutor, tutors and students (parents
use the student's account).

- **The same money rules as the Excel:** prices, admin fees, tutor fees, salaries and finance figures follow the
  rules of the school's CapyCourse workbook, and are checked against the Excel's own results.
- **The Excel stays up to date:** the app writes everything it knows into an updated copy of that workbook, with its
  formulas intact.
- **Phone and PC:** it works in the browser and installs on the phone's home screen.
- **Every change is safe:** each change shows a preview, can be undone, and is recorded in a change log.

## Features

| Area | What it does |
|---|---|
| **People and courses** | Students with several courses each, tutors, course rates per subject and class type, the tutor's fee worked out automatically, IDR or NTD pricing per course, each student's full name, WhatsApp number and LINE ID (one full name = one student) |
| **Schedule and lessons** | Weekly times generate lessons four weeks ahead; move, cancel or substitute single lessons; time zones per person (GMT+7 / GMT+8); students confirm attendance; tutors report attendance, sessions, topic, homework and the syllabus unit |
| **Payments** | Students pay before the lesson and upload a transfer proof; the admin accepts or rejects it with the receiving account; e-mail notice for each proof; automatic "no show · not paid" handling |
| **Tutors' pay** | Monthly salary per tutor with the workbook's rules, bonuses and corrections, salary payments after a review, and a bilingual A4 salary slip with a configurable layout |
| **Finance** | Bank balances per account (starting balance, deposits, withdrawals, current balance, month-end balances), income statement (revenue, tutor fees, gross profit, operating expenses, net income), revenue analysis, receivables by age, operating expenses, cash received |
| **Communication** | WhatsApp-ready payment reminders and a payment rule (keep teaching / warn / pause), shared lesson reports, invitations with sign-in codes: free links, no paid messaging service |
| **Planning** | Teaching hours, free slots and each tutor's weekly load against a healthy maximum |
| **Reports and learning** | Monthly student report (A4 / PDF), and per course a syllabus with progress from lesson reports, learning materials (links) and tasks scored 0–100 |
| **Data management** | Import with an item-by-item import note (before → after); every imported workbook and every exported copy kept in an import log and an export log, each with its change note, deletable one at a time |
| **Administration** | Branding (logo, names, colour), settings, practice (made-up) data for training, backups and restore with automatic safety copies, a daily self-check, an in-app user guide and version log |

## Excel integration

The school keeps its records in a CapyCourse Excel workbook. The app works alongside it:

- **Import:** reads the typed columns of the workbook (tutors, students, rates, settings, the year's pay rows, salary
  payments, accounts, expenses, teaching hours) with a preview, never the automatic columns, and never changes the
  file.
- **Export:** writes the app's data into an **updated copy** of the workbook. Only typed cells are written; the
  owner's dropdowns, formulas and other sheets stay as they are.
  - New sheets added: **CAPY FINANCE**, **CAPY EXPENSES** and **CAPY LESSON REPORTS**, their figures written as
    formulas.
  - Typed blocks added in the setup sheet (accounts, starting balances, teaching hours, student currency with a
    dropdown).
  - Lesson rows and records written with the student's full name; the setup sheet's columns are found by their
    headers, so inserted columns keep working.
  - A change note in the sheet WORKFLOW_CHANGE NOTE: what changed since the previous export.
- **OneDrive sync:** after a Microsoft sign-in, the app keeps one workbook in a shared OneDrive folder up to date by
  itself (Microsoft Graph, at times set in the app). Edits saved in the workbook by others pause the updates until
  they are imported, and an upload is refused if the file was saved in the meantime, so no edit is written over.
- **Verification:** every copy is checked before it is handed out:
  - only the allowed parts changed, and the dropdowns and formulas are kept;
  - every typed value equals the app;
  - each app sheet is complete.

  The formulas are additionally verified against the app in the installed Excel.

The full mapping (what is connected both ways, one way, or not at all) is in
[`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md), part 3.

## Roles and access

| Role | Access |
|---|---|
| **Admin tutor** | Everything: people, prices, payments, pay, finance, settings, data and the Excel copy |
| **Tutor** | Their own students (without prices or private details), lessons, reports, pay and slips, learning for the courses they teach |
| **Student** | Their own lessons, payments, monthly reports and learning tasks |

Sign-in uses a personal 8-character code and a password, with lockouts after repeated failures. Every form is
protected against forged requests.

## Tech stack

- **Backend:** Python 3.12, Flask 3, Jinja2 templates; one blueprint per area.
- **Database:** SQLite locally; PostgreSQL (psycopg 3) when a `DATABASE_URL` is set.
- **Excel:** the workbook is edited at XML level inside the file (never re-saved by a library), with openpyxl for
  reading.
- **Images:** Pillow for logo and payment-proof handling.
- **Front end:** server-rendered HTML, one stylesheet, light and dark themes, an installable web app (manifest and
  offline page); no front-end framework.
- **Tests:** pytest; Playwright (Microsoft Edge, headless) for screenshots.

## Getting started

**Requirements:** Windows, Python 3.12. Everything stays inside the project folder: Python libraries in `.venv/`,
portable tools (git) in `.tools/`. Nothing is installed system-wide.

1. **Libraries.** Create the virtual environment and install the pinned libraries:

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m pip install -r requirements_dev.txt   # tests and screenshots
   ```

2. **Private settings (optional).** Copy `.env.example` to `.env` and fill in the Gmail address and app password used
   for the payment-proof e-mails. Without them the app still runs; it just sends no e-mails.

3. **Start the app.** Double-click `start.bat`, or run:

   ```powershell
   .venv\Scripts\python.exe app.py
   ```

   It opens on http://127.0.0.1:5055 (this PC only).

4. **First visit.** Create the admin account, then *Data → Import* the CapyCourse workbook, or add *Practice data*
   to explore with made-up records.

For a PowerShell window with the project's own tools first on the path, run `. .\env.ps1`.

## Everyday commands

| File | Purpose |
|---|---|
| `start.bat` | Run the app locally on http://127.0.0.1:5055 |
| `test.bat` | Run the full test suite (made-up data only) |
| `update_excel.bat` | Build the updated Excel copy in `excel/exports/` and verify it (must report `CHECK OK`) |
| `release.bat "message"` | Tests → privacy check → commit → push to GitHub |
| `github_signin.bat` | One-time GitHub connection (browser sign-in; the key is kept encrypted inside the project), see [`docs/GITHUB_SIGNIN_EXPLAINED.md`](docs/GITHUB_SIGNIN_EXPLAINED.md) |

## Project structure

```
capy/                 the application
  templates/          pages and shared page parts (the menu is defined once in _nav.html)
  static/             app.css (the only stylesheet), app.js, icon
  i18n/               en.json and id.json (the same keys, checked by a test)
  edit.py             preview → save → read-back → change log → undo, for every record type
  money.py, tutor_pay.py, money_overview.py      the workbook's money rules, pay and finance
  importer.py, excel_*.py                        Excel import, the updated copy and its verification
tests/                automatic tests (pytest), made-up data only
scripts/              updated Excel copy, practice data, screenshots, privacy check, GitHub sign-in
docs/                 plan, milestones, decisions, issues, studies, explanations
data/                 local database and uploads       (private, never committed)
excel/                the workbook and its copies       (private, never committed)
```

## Testing and quality

- **157 automatic tests** (1 Dec 2026) cover:
  - the money rules, pay and finance;
  - the import, the Excel copy and its verification (including copies of copies);
  - access per role;
  - every text in both languages;
  - file naming.

  Tests run on a temporary database and upload folder with made-up data.
- **Screenshots** of every page type on PC and phone, in light and dark theme, after each interface change
  (`scripts/take_screenshots.py`).
- **The release script** stops on a failed test, or when the privacy check finds personal details or secrets in
  tracked files.

## Data and privacy

- **Never in the repository:**
  - personal data (the database, payment proofs, the workbook and its copies);
  - secrets (`.env`);
  - local tools.

  The `.gitignore` excludes them, and `scripts/check_private.py` blocks any release that contains them.
- **On screen:** account numbers and private details are masked and revealed on demand.
- **Payment proofs:** uploaded files are validated and resized.
- **Practice data:** clearly marked, never written into the real Excel copy, and removable in one step.

## Documentation

| Document | Contents |
|---|---|
| [`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md) | The complete description: the web app function by function, the Excel file, how both work together, the guideline, version log and backlog |
| [`VERSION_LOG.md`](VERSION_LOG.md) | Every version and what changed (also shown in the app under *What's new*) |
| [`PROJECT_PLAN.md`](PROJECT_PLAN.md) | Current status and how the project runs |
| [`docs/BRIEF.md`](docs/BRIEF.md) | The approved project brief: goal, users, scope |
| [`docs/milestones/`](docs/milestones/) | One file per milestone with its acceptance checklist; overview in `MILESTONES.md` |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Decision log: each important choice, the alternatives and the reason |
| [`docs/ISSUES.md`](docs/ISSUES.md) | Issue log: each problem found and how it was resolved |
| [`docs/FINANCE_TERMS.md`](docs/FINANCE_TERMS.md) | Finance terminology and the source of every finance line in the app and the Excel |
| [`docs/SETTINGS.md`](docs/SETTINGS.md) | Every configurable setting, where it is and its default |
| [`docs/ACCOUNTS.md`](docs/ACCOUNTS.md) | External services, their free limits and renewals |
| [`docs/studies/CAPYCOURSE_EXCEL_STUDY.md`](docs/studies/CAPYCOURSE_EXCEL_STUDY.md) | The workbook's typed and automatic columns and the money rules the app follows |
| [`docs/studies/REFERENCE_STUDY.md`](docs/studies/REFERENCE_STUDY.md) | Feature study of a comparable product and the resulting plan |
| [`docs/GITHUB_SIGNIN_EXPLAINED.md`](docs/GITHUB_SIGNIN_EXPLAINED.md) | Connecting the project to GitHub |
| [`docs/ONLINE_STORAGE_EXPLAINED.md`](docs/ONLINE_STORAGE_EXPLAINED.md) | The plan for going online: data, photos and hosting files |
| [`docs/archive/`](docs/archive/) | Answered question files |
| `CLAUDE.md`, `CLAUDE-Ansell.md` | Working rules for the AI assistant that builds the project |

The **user guide** for end users is inside the app (menu *User guide*), in English and Indonesian.

## Status and roadmap

- **Current:** version 0.17, in use locally with the school's real data. Milestones 1–14 are built.
- **Planned (backlog):**
  - online hosting on a free tier;
  - a public sign-up form for new students;
  - Google sign-in and calendar sync;
  - joining the workbook with the school's financial management file.

  The full backlog is in [`docs/PROJECT_SUMMARY.md`](docs/PROJECT_SUMMARY.md), part 5.

## Third-party licences

Flask, Werkzeug, Jinja2, itsdangerous (BSD-3-Clause) · psycopg (LGPL-3.0) · openpyxl (MIT) · Pillow (MIT-CMU) ·
pytest (MIT) · Playwright (Apache-2.0, development only). Exchange rates: ExchangeRate-API open access (free;
attribution shown in the app). Icons are drawn in the app itself; no external fonts or images.

---

© 2026 Capy Course. Private project; all rights reserved.
