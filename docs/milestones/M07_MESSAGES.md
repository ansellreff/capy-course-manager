# Milestone 7: Messages by WhatsApp (version 0.9)

**Built:** 27 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Plan approved by the owner (plan mode, 27 Nov 2026).

## What was built

- **Payment reminders** (`capy/reminders.py`, Payments → Reminders, admin only):
  - stages: before (1–3 days before a coming unpaid lesson), on the day, 3 / 7 / 14 days late (a lesson that took
    place, still owed from the start date; the money overview's rule);
  - one card per student; each lesson gets each stage once;
  - WhatsApp message in the student's language (wa.me link), Copy, Mark as sent (table `reminders_sent`, Undo);
  - "owe, nothing due today" with Remind now; sent history.
  - Stage switches in Settings → Payment settings.
- **The payment rule** (Settings → Payment settings): keep / warn / pause after 3 / 7 / 14 / 30 days.
  - Warn: student notice (Home, Pay), "Payment overdue" badge for staff, count on the admin Home.
  - Pause: coming lessons show "Paused · payment overdue" (computed, nothing stored; lifts when paid).
  - The Pay page now also lists lessons that took place and are still owed.
- **Share with student** (lesson page, the lesson's tutor or the admin): WhatsApp message to the student's phone with date, subject, tutor,
  attendance, topic, homework (not the notes); `lessons.report_shared_at`.
- **One account per student** (owner, 27 Nov 2026): the parent's name field is gone (form, page, practice data);
  the old column stays unused in the database so older backups still load; every "parent" text now says student.
- **One place for each job:** "Who still owes" links to Reminders (its own button removed).
- **The one Excel copy:**
  - Setup AB23:AD25 (payment rule, days, reminder stages, in words; read back on import);
  - sheet **CAPY LESSON REPORTS** (`capy/excel_reports.py`: every reported lesson of the year, formatted, filters,
    header frozen; no notes; no practice people; the subject by the CapyCourse rule);
  - CAPY BILLED MONEY part 7 (reminders sent per student, students overdue).
  - The check covers it (`check_reports_sheet`, the Setup labels and values).

## How to check it (acceptance checklist)

- [ ] Payments → Reminders: a student's card; Send with WhatsApp; Mark as sent; Undo.
- [ ] Settings → Edit payment settings: choose Pause, 7 days; a student over 7 days shows "Paused" on coming lessons.
- [ ] A reported lesson → Share with student: the message has topic and homework, no notes.
- [ ] Data → Download updated Excel: sheets CAPY BILLED MONEY (part 7) and CAPY LESSON REPORTS; Setup AC23:AC25.

## What was checked

- 94 automatic tests pass (5 new: stages, one card, mark as sent + undo, a switched-off stage, remind now; warn →
  pause → paid lets go; share without the notes, 403 for others; admin only; the Excel copy with both sheets,
  Setup AC23:AC25, part 7, a copy of a copy, read back by the import).
- The owner's workbook: `update_excel.bat` CHECK OK; all pages with the real data in ≤ 0.1 s.
- Both sheets drawn from a made-up copy and looked at; screenshots PC / phone, light / dark.
