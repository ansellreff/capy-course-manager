# Milestone 3: Pay before the lesson, several courses, the updated Excel copy (version 0.3)

**Built:** 26 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Plan approved 26 Nov 2026 (naming rule, one person with several courses, the import, the Excel copy, paying).

## What was built

- **Naming rule** (guideline 2.4, this project only): every file follows chapter 14; files renamed; a test keeps it.
- **One person, several courses** (Q1a): `users` = the person (one sign-in), `students` = one course (tutor,
  subject, class type, price, admin fee, status). Switch a course's tutor (coming lessons follow); **substitute**
  tutor on one lesson (reports it, fee with the substitute's admin-fee-free setting); lessons changed by hand are
  never remade. Older databases are converted once (tested).
- **Import of the owner's copy** (done 26 Nov 2026, checkpoint #1 first): 18 tutors, 163 people with 217 courses,
  9 course rates, settings, the Capycourse accounts; no problems.
- **Updated Excel copy** (`capy/excel_export.py`; Data → Download updated Excel; `update_excel.bat`): the app's data
  into a copy of the newest source workbook, typed columns only, dropdowns / formulas / other parts unchanged,
  "Break" added to the students' Active dropdown (E1), Entered by "App · tutor" (E2), "App #number" in the Note
  (E3), contact details never written (E4); each copy is checked (`verify()`); a lesson is written once, its payment
  added later on the same row.
- **Pay before the lesson:** Pay page (tick lessons → amount → how to pay → proof photo / PDF, shrunk in the
  browser), e-mail to the admin tutor (Gmail app password in `.env`), Payments page (accept with "paid into" /
  reject with reason / back to check), mark paid or not paid by hand (preview → save → undo), **No show · not paid**
  for student and tutor (Settings: at the start, N hours before, or off), Home cards for proofs and unpaid lessons.

## How to check it (acceptance checklist)

- [ ] Students shows each person once; a person with two tutors shows both courses on their page.
- [ ] I switch a course to another tutor; the coming lessons move. I put a substitute on one lesson; only that
      lesson changes, and it shows "Substitute for …".
- [ ] As a student (their sign-in code) I tick a lesson on Pay, upload a screenshot and send it.
- [ ] (After the e-mail set-up in the user guide, part 17) I get an e-mail for that proof.
- [ ] On Payments I see the photo and amount, accept it; the lesson shows Paid for the student.
- [ ] A lesson that starts unpaid shows "No show · not paid" for the student and the tutor; I mark it paid by hand.
- [ ] Data → Download updated Excel gives a copy that opens in Excel with my dropdowns and formulas working.
- [ ] Settings: I change "No show · not paid from" and the payment details students see.

## What was checked

- 48 automatic tests pass (made-up data): naming; person with two courses; switch tutor; substitute; old database
  converted; import groups same names; the Excel copy (typed columns only, dropdowns kept, other sheets byte for
  byte, a lesson never twice, payment added later, the check finds a wrong cell); proof → e-mail → accept; reject
  with reason → reopen; only photos / PDFs; nobody else's proof; no show for student and tutor; rule switched off;
  every page in both languages.
- `update_excel.bat` on the owner's copy: CHECK OK, nothing rewritten without reason.
- Screenshots (admin and student × PC / phone × light / dark) looked at. Fixed: the Pay page offered a lesson that
  had already started; "these 1 lessons"; badges floating in the middle of a lesson line.

## Not checked yet (needs the owner)

- Opening the exported copy in Excel itself (only Excel can say it opens without a repair message).
- A real e-mail (needs the Gmail app password in `.env`).

## Follow-up: version 0.4 (27 Nov 2026)

- Payment accounts as a list (add / edit / remove = archive / restore / undo; bank, account number, holder,
  currency, shown to students), on the Pay page as cards with "Copy number", in the Excel copy (Setup AV:AZ).
- Second reference study (UI / UX, `docs/studies/REFERENCE_STUDY.md` §6) and its patterns applied: examples in
  fields, "(optional)", switches, chips, + add buttons, payment chips and quick access tiles on Home.
- Practice data (2 tutors, 6 students, 18 lessons, 12 proofs) for testing; never in the Excel copy; removable.
- Polish after the owner's review: Settings in three parts (School details, Payment settings, Payment accounts),
  each with one Edit button; Undo right after Accept / Reject; no hidden "empty = default" in settings (the e-mail
  for proofs is written in its box); private values as dots with an eye button; calmer Home; phone-friendly
  label / value lists; "Not paid yet" on started lessons.

Checklist for you:
- [ ] Settings: one Edit button per part; Edit payment settings shows your e-mail in the box (eye button shows it).
- [ ] Payments: accept a practice proof, then tap Undo in the green message: it goes back to "To check".
- [ ] Settings → Payment accounts: fill in bank, number and holder of your 3 accounts (Fill in).
- [ ] Payments: accept one practice proof, reject one with a reason.
- [ ] Sign in as the practice student (code + practice123): see the Pay page with your account cards.
- [ ] When done testing: Data → Remove practice data.
