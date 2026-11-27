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
  still owes (WhatsApp reminder, Copy), Download for Excel (a new .xlsx: Summary with the Excel's labels, Lessons,
  Students, Accounts). Practice data shows a note with its share.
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
