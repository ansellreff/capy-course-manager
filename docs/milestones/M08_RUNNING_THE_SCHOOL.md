# Milestone 8: Running the school (version 0.10)

**Built:** 27 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Plan approved by the owner (plan mode, 27 Nov 2026).

## What was built

- **Expenses** (Money → Expenses, admin only; `capy/expenses.py`, entity `Expense`):
  - the month's list (date, category, what for, amount, paid from, note), per category, total;
  - Add / Edit / Remove (hidden, Undo); month picker;
  - an NTD account means the amount is in NTD (shown with its rupiah);
  - categories: Settings → Expense categories (list: add, edit, remove; a new name follows its expenses); starting
    list Rent, Internet & phone, Teaching materials, Marketing, Transport, Bank fees, Other.
- **Net income** = CapyCourse kept (RECORDS rule) − expenses: on This month, Year (with expenses per category) and
  Expenses; red below 0.
- **Teaching hours** (entity `TeachingHours`, `capy/free_slots.py`): on the tutor page (admin) and the tutor's own
  Profile (one shared part `_teaching_hours.html`); day, from, until (past midnight allowed), time zone.
- **Free slots** (Schedule → Free slots, `/schedule/free`): per tutor the load ("24 of 30 hours", meter green /
  orange / red) and the free times still ahead (teaching hours − that week's lessons, ≥ 30 minutes); week picker,
  subject filter; a tutor sees only their own card; the tutor's Home shows this week's hours.
- **Healthy hours per week** (Settings → School details, 30 to start, 1–80).
- **Notes on a weekly time** (preview, never a stop): outside the tutor's teaching hours; over the healthy hours.
- **The one Excel copy:**
  - new typed sheet **CAPY EXPENSES** (`capy/excel_expenses.py`): blue typed columns A:F, grey Amount IDR (formula,
    NTD × Setup AC16) and Entered by ("App · … · expense #id"); dropdowns for category (list in J) and account
    (Setup AV6:AV25); 500 rows; rows typed in Excel come into the app on import, never twice;
  - **CAPY FINANCE part 8**: kept, expenses, net income per month and expenses per category (formulas);
  - Setup **BB5:BF105** teaching hours (teacher, day, from, until, time zone) and **AC26** healthy hours, read back on
    import (for each teacher in the block the Excel's hours replace the app's);
  - the check covers all of it (`check_expenses_sheet`, part 8 lines, the hours block, AC26).

## After the owner's first look (27 Nov 2026)

- **Money → How it adds up** (`/money/details`, `money_overview.month_details`): every number on This month links to
  its part (the sum, per kind, per tutor with every row, per subject, received); Year cells open their month;
  Expenses' kept / net link there too.
- Account tables: expenses per account and what is left (app and CAPY FINANCE part 4, columns F:G).
- Checked in the installed Excel (read only, recalculated): fixed Received (RECORDS T = 0), the '—' subject line,
  corrections with Received ✓; 580 of 580 formula cells equal to the app with the same NTD rate.
- Practice data: lesson reports, expenses (marked `is_practice`, never in the Excel) and teaching hours.

## The Finance redesign (owner's second look, 27 Nov 2026)

- Money became **Finance**: one header (Month | Year, the period shared by every tab) and the tabs Overview, Revenue,
  Receivables, Expenses, Cash & accounts (`capy/money_pages.py`, `_finance_head.html`, `finance_*.html`); old
  addresses redirect.
- Finance terms everywhere (app, guide, CAPY FINANCE); every line names its RECORDS word. The word map for the
  later move into the Financial Management file: `docs/FINANCE_TERMS.md`.
- CAPY FINANCE in the Overview's order: 1 income statement (with operating expenses and net income), 2 by subject,
  3 by student, 4 cash by account, 5 receivables (with age), 6 operating expenses by category, 7 from the app.
- Checked: 109 tests; `update_excel.bat` CHECK OK; the owner's copy in the installed Excel 567 of 567 formula cells
  equal to the app (same NTD rate); every tab ≤ 0.10 s with the real data; screenshots PC / phone, light / dark.

## Third look (27 Nov 2026): CAPY FINANCE, the practice copy, opening balances

- The sheet CAPY BILLED MONEY is now **CAPY FINANCE** (renamed in a copy of an older copy, never twice).
- **Practice copy:** Data → *Include the practice data* → `excel/exports/practice/…_practice.xlsx` (PRACTICE COPY);
  the real copy and `update_excel.bat` never hold practice data.
- **Opening balances:** per account, a balance and its date (Settings → Payment accounts; Excel Setup BH:BJ); balance
  now = opening + cash in − salaries paid − operating expenses after that date (app: `_balances.html`; Excel: CAPY
  FINANCE part 4, with an (app) column for paid lessons not taught yet).
- **Found by opening the copies in Excel:**
  - writing a lesson row broke a SHARED formula group, so Excel refused the file (now unshared first, and checked);
  - substitute and NTD-priced lessons had another revenue in Excel (their price is now written in the row).
- **Checked:**
  - 114 tests;
  - CHECK OK on the real copy and the practice copy;
  - the real copy in Excel: 555 of 555 formula cells equal;
  - the practice copy in Excel: 664 cells, all equal except the substitute's subject split (FINANCE_TERMS.md §5).

## How to check it (acceptance checklist)

- [ ] Finance → Overview → tap Gross profit: Revenue tab, by tutor, every transaction; switch Month | Year.
- [ ] Finance → Expenses: the practice expenses with their badge; Receivables by age; Cash & accounts.
- [ ] Finance → Expenses → Add expense → Save; Edit; Remove; Undo. This month shows Expenses and Net income.
- [ ] Settings → Expense categories: rename one; its expenses follow.
- [ ] A tutor's page → Teaching hours → Add; Schedule → Free slots shows the free times and the load.
- [ ] A student's weekly time outside those hours: the preview shows a note.
- [ ] Settings → Payment accounts → Edit: opening balance and date; Finance → Cash & accounts: balance now.
- [ ] Data → switch on Include the practice data → Download: the practice copy (CAPY FINANCE, LESSONS, RECORDS with the practice rows).
- [ ] Data → Download updated Excel: sheet CAPY EXPENSES, CAPY FINANCE part 8, Setup BB:BF and AC26.

## What was checked

- 105 automatic tests pass (10 new: add / edit / remove / undo with net income; NTD account; admin only; categories;
  the Excel copy with CAPY EXPENSES, part 8, AC26, a copy of a copy, an expense typed in Excel imported once; free
  times minus lessons, past midnight, another time zone, a substitute, a cancelled lesson; over the healthy hours
  and the slot notes; a tutor's own hours and card only; same start and end refused; hours to the Excel and back).
- The owner's workbook: `update_excel.bat` CHECK OK; Money / Expenses / Year / Free slots with the real data in
  ≤ 0.09 s.
- CAPY EXPENSES and CAPY FINANCE drawn from a made-up copy and looked at; screenshots PC / phone, light / dark.
