# Milestone 6: Money overview (version 0.8)

**Built:** 27 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Questions and answers: `docs/archive/NEXT_MILESTONE_STUDY.md` (Q1 a; Q2: all nice-to-haves, arranged by me, every
core feature matched with the Excel; Q3 a, explained in the plan and the guide part 31).

## What was built

- **The rules** (`capy/tutor_pay.py`, one source): every pay row also has the price used, **billed** (= RECORDS O
  "Student paid": 0 for a bonus, else sessions used × price used) and **kept** (= RECORDS Q: billed − teacher's
  pay), plus who, which account, received on.
- **`capy/money_overview.py`**: this month (billed, received per account, paid in advance, still owed, no shows,
  teachers' pay, bonuses, kept, sessions, teachers, students, salaries paid, still to pay), the year (RECORDS rows
  114–122 + per subject), per account (rows 125+), per student, who still owes, the month's rows.
- **Pages** (`capy/money_pages.py`, menu "Money", admin only): This month (month chooser), Year, Per student, Who
  still owes (WhatsApp reminder, Copy). Practice data shows a note with its share. No Excel button here: the money is in the
  one updated Excel copy, downloaded only on the Data page (owner's reviews below).
- **Matched with the Excel:** nothing new is typed (the app's lessons already go into the tutors' areas with price,
  paid into, Received ✓, Received on). The import reads RECORDS AH114:AS117 and checks the app's billed, teachers'
  pay, bonuses and kept per month (`importer.check_money`).

## How to check it (acceptance checklist)

- [ ] Money → Year 2026: the lines equal your Excel's RECORDS rows 114–117, month by month.
- [ ] Money → This month: the four numbers; the note about the practice data; money in per account.
- [ ] Money → Who still owes: a student's lessons; Remind by WhatsApp opens the message.
- [ ] Download for Excel: open the file in Excel (Summary, Lessons, Students, Accounts).

## What was checked

- 87 automatic tests pass (5 new: billed / kept / owed / received / paid in advance / a bonus counting minus, a no
  show not billed, year + per student + the Excel download, the import money check same / different, admin only).
- The owner's workbook: the money check, 0 of 48 month-lines different (from the workbook). From the app's
  database the same, once the practice data is left out (it is in the app, never in the Excel: shown as a note).
- All pages open with the real data, each in under 0.15 seconds.
- `update_excel.bat` CHECK OK.
- Screenshots PC / phone, light / dark.

## The owner's review (27 Nov 2026) and what was changed

The owner: the money in Excel must be inside the one updated Excel file (the one worked on from the start), not a
separate file; the separate file looked raw, without formatting; one sheet instead of several, named
**CAPY BILLED MONEY**.

- **`capy/excel_money.py`**: the sheet CAPY BILLED MONEY in the updated Excel copy, written inside the file (new
  sheet part, workbook / relationships / content types; in a copy of a copy the same sheet is rewritten).
  - **One sheet, six parts:** per month (the RECORDS lines 114–122 + received + still owed), per subject, per
    student, per account (RECORDS 126–130), who still owes, only in the app.
  - **Live:** the numbers are formulas on CAPYCOURSE RECORDS (references to rows 114–122 and 126–130; SUMIFS / array
    formulas on O, T, J, K, L, A, C with the rows in use, Setup AC12), with the app's numbers as starting values.
    Values only where Excel cannot know: paid in advance, no shows, who still owes (marked "(app)").
  - **Formatted:** title band in the brand colour, note, section bands, grey headers, thin borders, Rp / NTD / date
    formats, totals with a double line, column A frozen, A4 landscape fit to width (styles added to styles.xml).
  - Without the RECORDS block (another workbook): the month lines are values.
- The separate download (`/money/export.xlsx`) is removed. Second review (owner): no Excel button on the Money pages
  either, and the Students page's list download removed: the one updated Excel file is downloaded only on the Data
  page, only by the admin tutor (tested: no other page has an Excel / CSV download; a tutor gets 403).
- **The check** (`check_money_sheet`): the sheet once in the workbook, the month lines' starting values = the app,
  received / still owed are formulas, every student of the year listed once.
- Checked: 89 tests (the money test now opens the sheet in the copy: formulas on RECORDS, starting values,
  formatting, a copy of a copy), `update_excel.bat` CHECK OK on the owner's workbook (208 rows), the sheet drawn
  from a made-up copy and looked at.
