# Milestone 13: full names, WhatsApp and LINE ID (version 0.15)

**Built:** 29–30 Nov 2026 · **Status:** built, waiting for the owner's check. Owner (29 Nov 2026): "the name is only a
nickname, so I added a new column … full name, WA / whatsapp number, and LINE ID … in CAPYCOURSE SETUP column Q, R,
and S … I want the full name to be shown in the CAPYCOURSE LESSONS and RECORDS, because student nickname is not a good
way to write a lesson record since there is a possibility more than one person has the same nickname". Choices: full
name, old rows converted; one full name = one student; Claude imports the owner's edited copy.

## What was built

- **Setup layout by header** (`capy/setup_layout.py`): the shift after P is found from "Teacher (the tag)" in row 5,
  the person columns by their headers (Full name, WA Number / WA, LINE ID). Reads, writes, dropdown ranges, the
  formulas in CAPY FINANCE / CAPY EXPENSES / CAPY LESSON REPORTS and the slip follow it. A workbook without the new
  columns works as before.
- **The student's person fields:** full name, WhatsApp number, LINE ID (Edit student); the course's own nickname
  (Edit course, "Nickname with this tutor"). The list and the student's page show the full name; search finds full
  names and course nicknames. Two-way with Setup Q:S; an empty Excel cell keeps the app's value.
- **One full name = one student** (`importer.apply_students`): a course moves to the person with its full name, with
  the payments of its lessons; a person left without a course is kept inactive with a note ("joined into student
  #…"), never deleted, and not listed. The import note shows *Joined* and *Split* (`importer.regroup_preview`).
- **Written names** (`capy/student_names.py`): the full name; "Full name (nickname)" when one full name has two
  courses with the same teacher; the nickname without a full name. Used by tutors' pay, Finance per student, CAPY
  LESSON REPORTS, and in the Excel: the lesson rows (old rows converted in the copy), RECORDS and the slip lookups, the
  Setup SUMIFS, the student dropdowns (`excel_export.full_name_formulas`, the same rule as a formula).
- **CAPY FINANCE per student:** one line per person (full name), its courses summed.
- **Fixes found on the owner's file:** the slip's marker and language as shared texts (no double tagline / contact
  rows), the slip's settings cells after the shift, a joined person set active again, and the copy's money check
  across days (the NTD rate of a recent day).

- **Slip number in RECORDS** (owner, 30 Nov 2026: "add another column next to Paid from … showing the Slip number
  from CAPYCOURSE SLIP cell B5"): grey column Z "Slip number (automatic)", one spilling formula with the slip's rule
  (CC-year-month-TEACHER). Made by Excel itself on a copy of the newest workbook (insert at Z, the empty separator
  removed so the summary stays at AG; every reference moved by Excel), then imported through Data → Import (import
  log #4, checkpoint #12). The app finds RECORDS' Note and Entered by by their header (`setup_layout.salary_columns`).

## How to check it (acceptance checklist)

- [ ] Students: the list shows the full name under the nickname; search a full name.
- [ ] Open a student: the full name under the title; Contact shows Full name, WhatsApp number, LINE ID.
- [ ] Edit student: type a LINE ID → Preview → Save; Data → Download updated Excel → Setup S has it.
- [ ] In the copy: CAPYCOURSE LESSONS and RECORDS show full names; the students' dropdown in a tutor area lists full
      names; RECORDS has no errors.
- [ ] RECORDS: column Z "Slip number" shows the same number as the slip (SLIP B5) for a tutor and month; Note is in
      AA, Entered by in AF.
- [ ] The rows to check by hand (in the 0.15 closing report) are right, or corrected in the Excel and imported again.

## What was checked

- 145 automatic tests (4 new in `tests/test_full_names.py`: the layout by header, Q:S both ways and a copy of a copy,
  split and join with the note and the hidden joined person, "Full name (nickname)"; 1 new in
  `tests/test_tutor_pay.py`: salary payments with the Slip number column, both ways, a copy of a copy).
- The Slip number workbook: import preview 0 changes (the notes read from AA); export #8 CHECK OK, 0 changes; a
  re-import 0 changes; in Excel 75 salary rows, 75 slip numbers, 0 errors after a full recalculation.
- The owner's edited workbook (`capycourse_export_2026-11-28_122914.xlsx`) imported through Data → Import
  (checkpoint #10, import log #2): 217 rows with a full name, 118 with a WhatsApp number, 0 LINE IDs; 10 joined,
  4 split; 3 tutors' bank details and start dates and 2 salary payments taken from the Excel.
- `update_excel.bat` CHECK OK (export #5); that copy imported again (checkpoint #11, import log #3: the 2,587 lesson
  rows now with full names); export #7 CHECK OK, 0 changes against the owner's own download #6; a third import: no
  changes.
- In the installed Excel (a separate hidden window): the copy opens, a full recalculation finishes, 0 error cells in
  Setup, LESSONS, RECORDS, SLIP and CAPY FINANCE (BANK ACCOUNT has the same 569 #N/A cells as the owner's own file).

## Follow-up: version 0.16 (30 Nov 2026)

Owner: "do the left out things for me: workflow change note sheet, slip number on the webapp, automatic check".

- **WORKFLOW_CHANGE NOTE** (`excel_workflow.texts`): the explanations name the workbook's own letters (Setup blocks
  AY:BC, BE:BI, BK:BM, AF18-AF26 after the Q:S insert) and add two: Setup Q:S (full names, one full name = one
  student) and RECORDS Z (Slip number), each only when the workbook has that column.
- **Slip number in the app:** each salary payment on the tutor's month page (and the tutor's My pay) shows
  "Slip no. CC-year-month-TUTOR", the same as SLIP B5 and RECORDS Z.
- **Automatic check of the rate allowance** (`tests/test_tutor_pay.py`): an NT$ lesson, a copy worked out at
  yesterday's rate passes, a difference no recent rate explains fails. It found that Net income was not covered;
  fixed.
- [ ] Tutors' pay → a tutor → a month with a salary payment: the line shows the slip number.
- [ ] In the newest copy, sheet WORKFLOW_CHANGE NOTE: the explanations about Setup Q:S and RECORDS Z.
