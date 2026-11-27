# Milestone 1: Foundation: people, courses and prices (version 0.1)

**Started / built:** 25 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.

## What was built

- Sign-in for the three roles with a sign-in code (+ e-mail for staff), first-time password, lock after 5 wrong
  passwords, sign-out. First-time setup of the admin tutor (online it needs the SETUP_CODE Vercel setting).
- Tutors, students, course rates, settings: lists, detail pages, add / edit with **preview → save → read back →
  undo**, change log. Nothing is deleted: tutors become not active, students stopped.
- The CapyCourse money rules (price, admin fee, tutor's fee; NTD students) in `capy/money.py` `terms()`.
- Import from a downloaded copy of the CapyCourse Excel file (typed columns only), with preview and a checkpoint.
- Backup download, restore (file or checkpoint), checkpoints before every import and restore.
- English / Indonesian, IDR / NTD (other currency small under every amount and while typing amounts), GMT+7 /
  GMT+8, light / dark / automatic; phone (bottom menu, cards) and PC (side menu, tables).
- User guide (both languages) and What's new inside the app; version page `/version`, health check `/health`.
- Safety: form keys against forged forms, safety headers, secure cookies online, no personal data in logs.

## How to check it (acceptance checklist)

- [ ] I open http://localhost:5055 and create my admin tutor account.
- [ ] I import my downloaded copy of the CapyCourse Excel file under **Data**, check the preview, and import.
- [ ] The tutors, their courses, the students and the course rates match my Excel file.
- [ ] A student's price per session and tutor's fee match the Excel file (Setup X).
- [ ] I change a student, see the preview, save, and undo it.
- [ ] I switch to Indonesian, NT dollars and Taiwan time in Profile, and the pages follow.
- [ ] On my phone (after the Vercel preview) the pages are readable and nothing is cut off.
- [ ] A tutor's sign-in code lets them choose a password and see only their own students.

## What was checked

- 24 automatic tests pass (money rules, dates, sign-in and roles, preview / save / undo, someone-changed-it-meanwhile,
  lock after 5 tries, import with a made-up workbook, backup / restore, every page in both languages).
- Screenshots of 12 page types × PC / phone × light / dark looked at; fixed: dates shown as mm/dd/yyyy (now
  "25 Nov 2026"), the student's level next to the name on the phone.

## Next

The owner's review; then GitHub + Vercel preview; then milestone 2.
