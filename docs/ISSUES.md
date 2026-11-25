# Issues log

| # | Issue | How it was handled | Where to look |
|---|---|---|---|
| 1 | The "your own browser" study route needs the Claude-in-Chrome add-on, which isn't connected and would change Chrome outside the project | Separate Edge window with its own profile inside `.tools`, deleted after the study | `scripts/study/`, `docs/reference-study.md` §4 |
| 2 | The local app stopped while files were half written (live reload) | Expected during building; restarted once all parts were there | — |
| 3 | Import preview crashed ("dictionary changed size during iteration"), found by the tests | Count only the three lists | `capy/importer.py` `plan()` |
| 4 | Date fields showed mm/dd/yyyy (the browser's own picker), easy to misread | Text field showing and reading "25 Nov 2026" (also Indonesian months, day-first numbers) | `capy/money.py` `parse_day()`, `form.html` |
| 5 | The page's safety rule blocks inline styles | All styling in the one stylesheet | `capy/static/app.css` |
| 6 | Vercel takes at most 4.5 MB per upload; the whole Excel workbook may be bigger | Import on this PC (80 MB limit), then move the data online with a backup file (small) | `capy/__init__.py`, guide part 7–8 |
