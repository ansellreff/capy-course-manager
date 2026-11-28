# Milestone 11: bank balances, the students' currency, the WORKFLOW sheet (version 0.13)

A revision asked by the owner on 28 Nov 2026 (the earlier milestone 11, Google, went to the backlog the same day).

**Built:** 28 Nov 2026 · **Status:** built, waiting for the owner's check. Owner's choices (28 Nov 2026): balances at
the top of Finance + a statement; CAPY FINANCE part 1, BANK ACCOUNT untouched; WORKFLOW in Indonesian, all sheets;
GitHub: prepared, the owner pushes.

## What was built

- **Finance → Overview:** first the bank balances (total current balance, one card per account; a warning and a link
  when an account has no starting balance).
- **Finance → Cash & accounts:** first each account: starting balance (date) + total deposits − total withdrawals
  (salaries, operating expenses) = current balance; the total; the balance at the end of each month of the period's
  year (`money_overview.account_moves`, `per_account(until=…)`, `month_end_balances`).
- **CAPY FINANCE part 1 ACCOUNT BALANCES** (was part 4): the same columns, the total, the month-end table (formulas up
  to each month's last day; app deposits not in RECORDS yet as numbers); parts 2–7 follow.
- **Students' currency:** Setup AA "Currency of S and T (IDR / NTD)" with a dropdown, written from each course's
  currency, read back on import (empty = guessed as before); RECORDS M6 / N6 and SLIP B15 convert by it (empty = the
  old rule by the account paid into). The web app shows the currency in the students list and on the student page.
- **WORKFLOW sheet:** six new explanations (F–K) and five new steps (5–9) in Indonesian, below the owner's rows.

## How to check it (acceptance checklist)

- [ ] Finance → Overview: the bank balances are the first thing; each account says whether it has a starting balance.
- [ ] Settings → Payment accounts → Edit → type the starting balance from your bank and its date → Finance shows the
      current balance you can compare with the bank.
- [ ] Finance → Cash & accounts: the statement and "Balance at the end of each month".
- [ ] Students: the Currency column; the NTD group class says NTD.
- [ ] Data → Download updated Excel → CAPY FINANCE part 1; CAPYCOURSE SETUP AA (dropdown); WORKFLOW.

## What was checked

- 135 automatic tests (new: `tests/test_currency.py`, `tests/test_workflow.py`, the bank-balances test).
- `update_excel.bat` CHECK OK on the owner's copy (3 NTD formulas switched, 11 WORKFLOW lines).
- In the installed Excel (the owner's real copy, read only): all 559 formula cells equal the app; RECORDS M:O (2,627
  rows) without an error; the slip without an error; the AA dropdown IDR / NTD; one student course in NTD.
- **Round trip with the owner's real files (28 Nov 2026):** importing the newest updated copy as a preview changed nothing (18 tutors, 217 courses, 9 rates, 2,635 pay rows, 74 salary payments all the same; salary and money checks equal). On a temporary copy of the database, 8 changes typed and saved in the installed Excel (a student's note and currency, a course rate, healthy hours, a starting balance, teaching hours, a lesson row, a salary payment, an expense) all arrived; importing again changed nothing; exporting again gave CHECK OK; importing that export added nothing twice. The temporary copies were deleted.
