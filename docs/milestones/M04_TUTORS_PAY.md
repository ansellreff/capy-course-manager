# Milestone 4: Tutors' pay and the salary slip (version 0.5)

**Built:** 27 Nov 2026 · **Status:** done: the owner approved 0.6 on 27 Nov 2026.
Questions and answers: `docs/archive/TUTOR_PAY_STUDY.md` (Q1a, Q2a with strict role views, Q3b with a language
switch on the slip, also in the Excel).

## What was built

- **The rules** (`capy/tutor_pay.py`), the same as the Excel (RECORDS L / P, the SLIP, Salary payments U:AD): app
  lessons count only when reported Present; Excel rows: blank sessions = 1, a Bonus counts its amount, a Correction
  without a student counts its amount, a typed teacher's pay wins, the NTD account means NTD prices × the rate.
  Still to pay counts from the start month (Settings start date), like the Excel's "Still to pay (from the start
  month)".
- **Import of the Excel's pay rows** (`capy/importer.py`): every row of the 30 tutor areas and RECORDS U:Z of the
  Excel's year, typed columns only; rows the app wrote itself are skipped; rows deleted in the Excel go (that year
  only). The preview checks the app's salary per tutor per month against RECORDS AG6:AS55.
  Done for the owner on 27 Nov 2026 (checkpoint #5 first, `scripts/import_tutor_pay.py`, pay part only; the script was removed on 28 Nov 2026, Data → Import does the same):
  2,635 rows, 74 salary payments; the check: 0 tutor-months differ.
- **Pages** (`capy/tutor_pay_pages.py`): Tutors' pay (month, tutors, totals, earlier months still to pay), a tutor's
  month (how the salary is made, per student, every row, salary payments), the salary slip (EN / ID switch, print /
  PDF, A4), My pay (tutors). Home: a salary chip (admin), My pay this month (tutor).
- **Bonus, Correction, Salary payment** (`capy/edit.py`): preview → save → undo; a new salary payment starts with the
  still-to-pay amount; a correction needs sessions or an amount and a reason.
- **Who sees what** (owner's note on Q2): tutors see their own fee but not the price, admin fee, e-mail, address,
  birth date, notes, paid-into account or pay notes; their pay pages hide the admin's accounts and notes. Guide part 25.
- **Excel copy** (`capy/excel_export.py`): bonuses / corrections into the tutor's area (Entered by
  "App · … · pay #id"), salary payments into RECORDS U:Z (+ AE "App · … · salary #id"), the SLIP in two languages
  (H7 dropdown, 24 texts follow it with IF formulas), Setup AB18:AD18 the English slip footer; the check covers all of
  it (once each, the values, no other SLIP cell changed).

## How to check it (acceptance checklist)

- [ ] Tutors' pay → October 2026: every tutor shows Paid, with the same salary as your Excel's slip of October.
- [ ] Tutors' pay → November 2026: the tutors with lessons so far; tap one, check the lines per student.
- [ ] Salary slip of a tutor: switch English / Bahasa Indonesia; Print / save as PDF gives one A4 page.
- [ ] A practice tutor: + Bonus, + Correction, + Salary payment (the amount is filled in), then Undo one.
- [ ] Sign in as a practice tutor: My pay shows only their months; a student page shows no price.
- [ ] Data → Download updated Excel → CAPYCOURSE SLIP → H7 = English: the slip turns English.

## What was checked

- 68 automatic tests pass (made-up data), 9 new: the rules row by row, the import with its check (same, different,
  a deleted row), bonus / correction / salary payment with preview and undo, the slip in both languages, what a tutor
  and a student may see, the Excel copy (bonus and salary payment once, the slip language, chained copies).
- The owner's workbook: the app's salary per tutor per month equals the Excel's summary for all 2026 months, from the
  workbook and from the app's database; the still-to-pay per month matches the Excel's own row.
- `update_excel.bat` on the owner's copy: CHECK OK (24 slip texts in two languages, English footer added).
- Screenshots (admin, tutor, student × PC / phone × light / dark, and the slip as printed) looked at. Fixed: the slip
  table ran off a phone screen; a long student cell was squeezed; dates wrapped.

## Not checked yet (needs the owner)

- Opening the copy in Excel itself and switching SLIP H7 (only Excel can show the recalculated slip).
- Printing a slip on paper.

## The owner's review (27 Nov 2026) and what was changed: version 0.6

The owner's points: (1) only previous / next month makes it hard to navigate; (2) the direct "+ Salary payment" at
the top of Tutors' pay pays without seeing the lessons and which students paid: unsafe; check other such buttons;
(3) the slip doesn't match the Excel and has no logo; a brand setting (logo, identity) like the reference app,
choose which brand parts go on the slip, and arrange the slip's content with a good visual UI. Fix before
milestone 5; every change also in the Excel copy.

- **Month chooser** (`_month_picker.html`): ‹ month ▾ › + This month; the month opens a grid of months per year with
  dots (salary still to pay / all paid / before the start date). Tutors' pay, a tutor's month, the Schedule (a month
  opens the week of its 1st); My pay: year buttons.
- **Salary payment only after the review**: no button on the list (a "Check and pay" link per tutor instead); the
  tutor's month in 4 steps with the students' payment per student line and per lesson (app lessons: paid; Excel
  rows: Received ✓), "Pay this salary" with a checklist at the bottom; `/edit/salary/new` without a tutor and month
  goes back to Tutors' pay; the form and preview show the month's review, tutor and month fixed, a warning above
  still to pay.
- **Other such buttons checked**: accepting a proof no longer picks the first account silently (the account must be
  chosen); removing a payment account and removing the logo ask first. Checked and fine: student "can't come"
  (changeable), lesson "Mark as paid" (form + preview), import / restore / practice removal (preview pages),
  bonus / correction (from the tutor's month, preview + undo).
- **Brand** (`capy/brand.py`, Settings → Brand): logo (checked with Pillow, turned upright, photo data removed, 512 px,
  kept in the database, undo), school name (moved here from School details), app name, tagline, contact line, main
  colour (6, contrast checked light / dark). The Excel slip's logo was taken into the app (checkpoint #6); the import
  takes it while the app has none.
- **The slip like the Excel** (`_slip.html`): its layout, sizes, grey header, 25 lines, double line, Arial; one A4 page.
- **Slip designer** (`capy/slip_layout.py`, Settings → Salary slip layout): blocks dragged (pointer events, mouse
  and touch) or ↑ ↓ (also without JavaScript), shown / hidden, top parts, logo place and size, brand colour, titles
  ID / EN; made-up sample slip in both languages changes live; preview shows the slip; undo.
- **Excel copy** (`capy/excel_slip.py`): the SLIP's rows B:G rewritten in the layout's order (shown first, hidden
  ones after the print area, hidden), column A and H stay on their rows, formulas follow moved cells (D12 → F40,
  SUM(D15:D39), the conditional format), marker H100 for copies of copies; title from Setup AC19 / AC20, new top
  lines from AC21 / AC22 (labels AB19:AB22); brand colour / logo-left as copied styles; the app's logo picture,
  its place, size and hidden state; the print area to the last shown row. The check covers all of it.

### How to check it (acceptance checklist, 0.6)

- [ ] Tutors' pay → tap the month → choose another month directly (also on a tutor's month and the Schedule).
- [ ] Tutors' pay has no "+ Salary payment"; "Check and pay" → steps 1–4 → "Pay this salary" → the form shows the month.
- [ ] Settings → Brand: change the colour; change the logo, then Undo.
- [ ] A slip next to your Excel slip: same layout, logo top right.
- [ ] Settings → Change the slip layout: drag a part, hide one, logo left → Preview → Save; open a slip.
- [ ] Data → Download updated Excel → CAPYCOURSE SLIP: the same order, the logo, the colour; H3 / H4 / H7 still work.

### What was checked (0.6)

- 76 automatic tests pass (8 new: month chooser, salary payment only after the review, proof needs an account, logo
  checked / shrunk / undo, brand on every page, slip like the Excel + designer, the Excel copy following the layout
  (and a copy of a copy), the check finding a slip out of order).
- The owner's workbook: `update_excel.bat` CHECK OK (53 slip rows, the app's logo); an unusual layout (table first,
  bank and slip number hidden, logo left large, colour, tagline) tried on a scratch copy without saving: check OK,
  and back to the normal layout on a copy of that copy: check OK.
- Screenshots PC / phone, light / dark, the open month chooser, the designer; the printed slip: 1 A4 page (ID and EN).
  Fixed on the way: the phone slip table (hiding the No. column broke the columns), headings broken mid-word in the
  sample, the print spilling onto a second page, a too-small file button.
