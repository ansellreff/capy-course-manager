# Capy Course Manager

A web app for Capy Course (English and Mandarin lessons): tutors, students, course rates and the CapyCourse money
rules in one place, for the admin tutor, the tutors and the students (a parent uses the student's sign-in). Works in
the browser on a phone and a PC.

## Start it on this PC

Double-click **`start.bat`**. The app opens at **http://localhost:5055** (only reachable from this PC).
Close the black window to stop it.

## Other double-click files

| File | What it does |
|---|---|
| `start.bat` | Runs the app on this PC |
| `test.bat` | Runs all automatic tests (made-up test data only) |
| `release.bat` | Tests → privacy check → saves to GitHub; Vercel then publishes the new version |

## Where things are

| Folder / file | What |
|---|---|
| `capy/` | The app: pages (`templates/`), look (`static/app.css`), texts in two languages (`i18n/`) |
| `docs/` | Plan, brief, milestones, issues, decisions, accounts, studies |
| `tests/` | Automatic tests |
| `scripts/` | Helpers: screenshots, privacy check, the reference study |
| `CHANGELOG.md` | The version log (shown in the app under *What's new*) |
| `data/` | The database on this PC (private, never uploaded) |
| `materials/` | Your own files and private captures (never uploaded) |
| `.venv/`, `.tools/` | Python libraries and portable tools, inside the project only |

## Licences

Flask, Werkzeug, Jinja2, itsdangerous (BSD-3), psycopg (LGPL-3), openpyxl (MIT), pytest (MIT), Playwright
(Apache-2.0, tests only). Exchange rates: ExchangeRate-API open access (free, credit link shown in the app).
Icons are drawn in the app itself. No outside fonts or images.
