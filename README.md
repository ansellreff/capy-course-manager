# Capy Course Manager

A web app for Capy Course (English and Mandarin lessons): tutors, students, course rates, the weekly schedule,
lesson reports and the CapyCourse money rules in one place, for the admin tutor, the tutors and the students (a
parent uses the student's sign-in). Works in the browser on a phone and a PC.

## Start it on this PC

Double-click **`start.bat`**. The app opens at **http://localhost:5055** (only reachable from this PC).
Close the black window to stop it.

| Double-click file | What it does |
|---|---|
| `start.bat` | Runs the app on this PC |
| `test.bat` | Runs all automatic tests (made-up test data only) |
| `update_excel.bat` | Makes the updated Excel copy from the app's data (`excel/exports/`) and checks it |
| `release.bat` | Tests → privacy check → saves to GitHub; Vercel then publishes the new version (later) |
| `github_signin.bat` | Once, later: connects the project to GitHub (see `docs/GITHUB_SIGNIN_EXPLAINED.md`) |

## The documents, and what each one is for

| File | For | What it holds |
|---|---|---|
| `VERSION_LOG.md` | **You and the app's users** | **The version log**: every version, its date and what changed, in plain words. The app shows it under *What's new* |
| `README.md` | You | This page: how to start, what every file is for |
| `PROJECT_PLAN.md` | You and Claude | Where the project stands, its rules, how to run it |
| `docs/PROJECT_SUMMARY.md` | **You, and whoever continues after the migration** | Everything built so far, function by function with its rules, the Excel copy sheet by sheet, the 0.13 currency change, how it is built, the owner's rules, the whole backlog and what is left to do |
| `docs/FINANCE_TERMS.md` | You and Claude | The finance words (old → new) and where each Finance / CAPY FINANCE line comes from, for the later move into the Financial Management Excel |
| `docs/BRIEF.md` | You and Claude | The one-page brief you approved: goal, users, must-haves, out of scope |
| `docs/milestones/` | You and Claude | One file per milestone (`M01_…`, `M02_…`: what was built, your checklist) + the overview table in `MILESTONES.md` |
| `docs/DECISIONS.md` | You and Claude | Every important choice and why, so later sessions don't undo it |
| `docs/ISSUES.md` | You and Claude | Every problem found and how it was handled |
| `docs/SETTINGS.md` | You | Every setting you can change in the app, where, and its default |
| `docs/ACCOUNTS.md` | You | Outside services (GitHub, Vercel, Neon …), their free limits and renewals |
| `docs/studies/CAPYCOURSE_EXCEL_STUDY.md` | Claude | Which Excel columns are typed and which are automatic, and the money rules the app copies |
| `docs/studies/REFERENCE_STUDY.md` | You and Claude | What damping.asia does, feature by feature, with the plan (first version / later / left out) |
| `docs/studies/EXCEL_AND_APP_STUDY.md` | **You (open questions)** | The Excel file vs. the reference vs. the app, and how they work together |
| `docs/GITHUB_SIGNIN_EXPLAINED.md` | You | Why GitHub needs a token, step by step (only needed at the end) |
| `docs/ONLINE_STORAGE_EXPLAINED.md` | You | Where the data, photos and Excel copy go on the day the app goes online |
| `docs/archive/` | Record | Answered question files (the answers are in the brief and the decision log) |
| `CLAUDE.md`, `CLAUDE-Ansell.md` | Claude | Your guideline and this project's own rules; Claude reads them every session |

The **user guide** is inside the app (menu *User guide*), in English and Indonesian.

## Where things are

| Folder | What |
|---|---|
| `capy/` | The app: pages (`templates/`), look (`static/app.css`), texts in two languages (`i18n/`) |
| `tests/` | Automatic tests |
| `scripts/` | Helpers: screenshots, privacy check, the updated Excel copy, the tutors' pay import, practice data, GitHub sign-in, the reference study |
| `data/` | The app's database on this PC, and `data/uploads/` the payment proofs (private, never uploaded) |
| `excel/source/` | Your copy of the CapyCourse workbook, as you gave it (private, never uploaded, never changed) |
| `excel/exports/` | The updated copies the app makes for you (`capycourse_export_<date>_<time>.xlsx`) |
| `materials/` | Private captures of the reference site (never uploaded) |
| `.venv/`, `.tools/` | Python libraries and portable tools, inside the project only |

## When something doesn't work

| What you see | What to do |
|---|---|
| http://localhost:5055 doesn't open | Double-click `start.bat` and wait for the black window to say "Running on http://127.0.0.1:5055". Keep that window open. |
| "The form expired" | Go back, refresh the page (F5), and do it again. |
| "Too many wrong passwords" | Wait 15 minutes, then try again. |
| The import preview shows, but no tutors / students appear | The preview saves nothing: press **Import now** on the preview page. |
| The import says the file is too big (online) | Import on this PC, then Data → Download backup, and restore that file online. |
| Online: "No database is connected yet" | Vercel → the project → Storage → connect the Neon database → Deployments → Redeploy. |
| Online: the setup code is missing | Vercel → the project → Settings → Environment Variables → add SETUP_CODE → Redeploy. |
| The exchange rate at the bottom has an old date | The rate service didn't answer; the app keeps the last rate and tries again the next day. |

## Licences

Flask, Werkzeug, Jinja2, itsdangerous (BSD-3), psycopg (LGPL-3), openpyxl (MIT), Pillow (MIT-CMU), pytest (MIT), Playwright
(Apache-2.0, tests only). Exchange rates: ExchangeRate-API open access (free, credit link shown in the app).
Icons are drawn in the app itself. No outside fonts or images.
