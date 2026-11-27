# Milestone 9: Monthly student report (version 0.11)

**Built:** 28 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Plan approved by the owner (plan mode, 27 Nov 2026): N3 only; the sign-up form (N4) is in the backlog.

## What was built

- **The report** (`capy/monthly_report.py`, `monthly_report.html`):
  - one A4 page per student and month, in the slip's look (brand, logo place and size, colour from the slip layout);
  - English or Indonesian;
  - courses, attendance (present / absent / excused, sessions), every reported lesson (date, subject, tutor,
    attendance, topic, homework; no tutor notes);
  - the month's payments (revenue, paid, outstanding: `money_overview.per_student`), hideable;
  - print / save as PDF.
- **Sharing:** WhatsApp message in the student's language (attendance, the link once the app is online), marked in
  `monthly_reports_shared`, with Undo.
- **Where:**
  - Students → Monthly reports (the month's list, "Not shared yet"; `_students_tabs.html`);
  - the student page button;
  - the student's menu: My monthly reports.
- **Who sees what:**
  - the admin tutor: everything;
  - a tutor: their own students, only their lessons, no payments;
  - a student: their own.
- **Excel:** CAPY LESSON REPORTS part "PER STUDENT PER MONTH" (COUNTIFS / SUMIFS on the lesson rows; shared on), with
  its check.
- **Practice data:** monthly reports, one already shared (`add_practice_extras`); removed with the practice data.

## How to check it (acceptance checklist)

- [ ] A student's page → Monthly report → November; switch language; switch Show payments off; Print / save as PDF.
- [ ] Students → Monthly reports → Not shared yet → Share → WhatsApp opens; back in the app the month says shared;
      Undo.
- [ ] Sign in as Practice Student Andi → My monthly reports.
- [ ] Data → Download updated Excel → CAPY LESSON REPORTS → PER STUDENT PER MONTH.

## What was checked

- 118 automatic tests (4 new: the numbers and no notes; share + Undo; tutor / student access; the Excel part, a copy
  of a copy).
- `update_excel.bat` CHECK OK; the copies in the installed Excel; screenshots PC / phone, light / dark, the printed
  A4 page.
