# Milestone 2: Schedule and lessons (version 0.2)

**Built:** 26 Nov 2026 · **Status:** built and checked on this PC; waiting for the owner's review.
Your answers (26 Nov 2026, all **a**, as built): only Present counts, "can't come" stays for you to move or cancel,
4 weeks ahead (`docs/archive/SCHEDULE_STUDY.md`).

## What was built

- **Weekly times** per student (day, time, length, time zone, optional first / last day, active) → lessons made
  4 weeks ahead (`capy/schedule.py`). Lessons are stored once in UTC and shown in each person's time zone.
- **Schedule** page (week, previous / next, one tutor), **lesson** page, **Move or cancel**, **Add a lesson**.
- **Lesson report** by the lesson's own tutor or the admin tutor (attendance, sessions, topic, notes, homework),
  with the same preview → save → undo; **To report** list.
- **Tutor's pay per lesson** on the lesson page (CapyCourse `terms()` × sessions that count).
- **Students** answer "I'll be there" / "I can't come" (Home, My lessons, the lesson page); the admin tutor's Home
  lists the "can't come" lessons.
- Home pages: lessons today, to report. A student on break / stopped: coming untouched lessons removed, back when
  active again. A new tutor for a student: coming untouched lessons follow.
- Backups and checkpoints include weekly times and lessons; older backup files still restore.

## How to check it (acceptance checklist)

- [ ] I give a student two weekly times; the next 4 weeks of lessons appear under Schedule.
- [ ] I move one lesson to another day; it stays moved, and the old day stays empty.
- [ ] I cancel a lesson; it shows crossed out.
- [ ] As a tutor (their sign-in code) I see only my lessons and report one; the tutor's pay shows on it.
- [ ] As a student I tap "I can't come"; my Home (as admin tutor) lists it.
- [ ] I switch to Taiwan time in Profile; the lesson times move by one hour.
- [ ] I put a student on break; their coming lessons disappear; back to active, they come back.

## What was checked

- 32 automatic tests pass (8 new: time zones, counting, 4 weeks made, no lessons before a weekly time existed,
  moved lesson not made again, tutor may report only own lessons, student answers own lessons only, on break).
- Screenshots of 17 page types (admin and student) × PC / phone × light / dark looked at. Fixed: a student saw
  their own name on every lesson (now the tutor's), smaller names in the narrow day columns.

## Next

The owner's review; the questions in `docs/studies/EXCEL_AND_APP_STUDY.md`; then milestone 3 (money in).
