# What comes after milestone 5: what I found, my proposal, your questions

**Date:** 27 Nov 2026 · **Status:** waiting for your answers. Nothing is built yet.

Write your choice on each **Answer:** line, save the file and tell me in the chat.

---

## 1. What I found

**One must-have from the brief is still missing: the money overview of the students' side.** In the reference
study you marked it **M** (row G2): per month, what was billed, paid, not paid and still outstanding, per student
and per subject, plus a download for Excel. Today the app has:
- each lesson's payment (Payments, the lesson page);
- tutors' pay (milestone 4);
- a download of the student list.

There is **no page that adds it up**: how much came in this month, who still owes for which lessons, how much
Capy Course itself earned (the admin fees). Your Excel works this out in RECORDS; the app should show the same.

**The nice-to-haves (N) from the reference study**, still open:

| # | Feature | Free? | Size |
|---|---|---|---|
| N1 | Share a lesson report with the parent by WhatsApp (a ready message, like the Invite) | yes | small |
| N2 | Payment reminders (3 days before, on the day, 3 / 7 / 14 days late) and a payment rule (keep teaching / warn / pause lessons), as WhatsApp messages you send | yes | medium |
| N3 | Monthly student report as a PDF to share with parents (lessons, attendance, topics, homework) | yes | medium |
| N4 | A public sign-up form for new students (their details, days, times, subject, trial lesson); you accept or reject | yes | medium |
| N5 | Free slots and each tutor's weekly load (e.g. Monday 08–16 still free; 24 of 30 hours) | yes | small |
| N6 | Operating expenses and net income (income − tutors' pay − expenses) | yes | medium |
| N7 | Materials, tasks and a syllabus per course for students | yes | large |
| N8 | Google sign-in, Google Calendar sync | yes, needs a Google setup by you | medium |

Milestone 6 (joining the CapyCourse Excel file and the control panel) stays **later**, as you decided (Q11). That
part belongs to the Financial Plan Automation project.

## 2. My proposal

**Milestone 6 becomes "Money overview"** (the missing must-have), version 0.8:
- **This month at a glance:**
  - billed (lessons held and paid in advance);
  - received, per account;
  - not paid yet, and no shows;
  - Capy Course's own income (the admin fees);
  - tutors' salaries;
  - what is left.
- **Per student:** lessons, paid, still owed, with a tap to the lessons; a list "who still owes" with a ready
  WhatsApp reminder (the start of N2).
- **Per subject and per month** for the whole year, with the same month chooser as Tutors' pay.
- **Download for Excel** (one file, the month's rows), and the numbers checked against your Excel's RECORDS for the
  months imported, like the pay check in milestone 4.
- The Excel copy stays as it is: everything here is worked out from data already in it (no new typed columns).

The old milestone 6 (joining the Excel file and the control panel) moves to 7, still "later".

## 3. Questions

### Q1. The next milestone

- **a)** Money overview, as proposed above (the missing must-have). (recommended)
- **b)** Start with nice-to-haves instead (choose them in Q2).

**Answer:**a) okay i agree

### Q2. Which nice-to-haves after that, in which order?

Write the numbers in your order (e.g. `N2, N1, N5`), or "none for now". My suggestion: **N2, N1, N5**. They are
small, free, and save you the most WhatsApp typing.

**Answer:**you can add all of the nice to have features, set a milestone for that, help to arrange the milestone for me. i’ll follow your recommendation. Don’t forget to integrate it with the excel files, any core features in the web app should be matched, compatible and exportable to the excel version. 

### Q3. "Billed" in the money overview counts

- **a)** every lesson that took place (Present) plus every lesson already paid in advance. Like your Excel, where a
  row is a lesson held. (recommended)
- **b)** every planned lesson of the month, also future ones (a forecast of the whole month).

**Answer:**a) but please explain more in your plan mode.

---

## My review of your answers (27 Nov 2026)

- **Q1 a:** milestone 6 is the Money overview (version 0.8). Built; see `docs/milestones/M06_MONEY.md`.
- **Q2:** all nice-to-haves, arranged into milestones 7–11 (`docs/milestones/MILESTONES.md`): 7 WhatsApp messages
  (reminders + payment rule, lesson report to the parent), 8 expenses + free slots, 9 monthly report + sign-up form,
  10 learning, 11 Google (after going online). Your Excel note became a rule for every milestone: account-book data
  goes into the updated Excel copy (with the check), everything else gets its own Download for Excel.
- **Q3 a, explained:** billed = the lessons that took place (like the Excel's "Students paid"); lessons paid before
  they take place are shown as "paid in advance" and become billed in the month they take place. The example is in
  the user guide, part 31.
