# Milestone 10: Learning: syllabus, materials, tasks (version 0.12)

**Built:** 28 Nov 2026 · **Status:** built, waiting for the owner's check.
Plan approved by the owner (plan mode, 28 Nov 2026). Owner's choices: materials as **links only**, **each student
their own syllabus**, tasks with a **score 0-100**.

## What was built

- **The Learning page per student course** (`capy/learning.py`, `learning.html`; route `/courses/<id>/learning`):
  - **Syllabus:** the course's own units in order (table `syllabus_units`); add / edit / remove (Undo), move up / down;
    "Copy from another student" (units + materials, logged, Undo; separate afterwards); progress "n of m units done"
    and the dates taught;
  - **Materials:** links only (table `materials`; http(s), checked), optionally per unit;
  - **Tasks** (table `tasks`): given by the tutor (title, what to do, due date, unit, link); handed in by the student
    (`TaskHandIn`: done, note, link to the work); scored 0-100 with a comment (`TaskScore`). States: to do, late,
    handed in, scored; the average.
- **Built into what exists:**
  - the lesson report: "Unit taught" (`lessons.unit_id`), the only way a unit becomes done; the lesson page shows it;
  - the monthly report: units covered, syllabus progress, the month's tasks with scores and the average;
  - Homes: "Tasks to score" (admin tutor, tutors; `/tasks/to-score`), "Tasks to do" (students); the student menu:
    My learning (`/my-learning`); the student page: a Learning button per course.
- **Who does what:** the admin tutor everything; a tutor the courses they teach; a student sees their own and hands
  tasks in (not after scoring). The edit and Undo routes now let each record kind decide (`allowed`).
- **Excel** (CAPY LESSON REPORTS, the one updated copy): a Unit column (J); SYLLABUS UNITS (Taught this year =
  COUNTIFS on the lesson rows, Taught in other years from the app, Done = IF); SYLLABUS PROGRESS (units done / in total
  = COUNTIFS on the unit rows, done %); TASKS AND SCORES (course average = AVERAGEIFS). Checked by
  `check_reports_sheet` (also "done" equal to the app).
- **Practice data:** a syllabus of six units on the practice course with the most lessons (two done by its lesson
  reports), the same list copied to a second practice course, three materials, tasks in every state; removed with the
  practice data; only in the practice copy of the Excel.

## How to check it (acceptance checklist)

- [ ] Students → a student → Learning → Add unit (three times), move one up, remove one and Undo.
- [ ] Another student → Learning → Copy from another student → change a unit; the first student's list stays the same.
- [ ] Report a lesson with "Unit taught": the unit shows Done with the date, "1 of 3 units done".
- [ ] Materials → Add material with a link → it opens in a new tab.
- [ ] Tasks → Give a task; sign in as the student → My learning → Hand in; back as yourself: Home → Tasks to score →
      Give a score 85.
- [ ] The student's monthly report shows the units covered, the progress and the score.
- [ ] Data → Download updated Excel (also with practice data) → CAPY LESSON REPORTS: Unit column, SYLLABUS UNITS,
      SYLLABUS PROGRESS, TASKS AND SCORES.

## What was checked

- 129 automatic tests (11 new in `tests/test_learning.py`: units add / move / remove / Undo; copy = a separate list;
  a report's unit → done; links only; hand in → score 0-100 (101, -1, 85.5, abc refused); late; another tutor 403;
  the monthly report's part; the Excel parts with their values, a copy of a copy; practice learning only in the
  practice copy and removed with it; a saved task cannot be moved to another course through the form).
- `update_excel.bat` CHECK OK on the owner's copy.
- In the installed Excel (a practice copy of the owner's workbook, deleted afterwards): 713 formula cells, all equal to
  the app except the 4 cells of the known substitute-subject split (FINANCE_TERMS.md §5); every CAPY LESSON REPORTS
  formula, the new parts included, equal.
- Pages ≤ 0.1 s on the app's data; screenshots PC / phone × light / dark (also the printed A4 report).
- Practice learning added to the app's practice data (checkpoint first).
