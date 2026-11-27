# Schedule and lessons: questions (milestone 2)

**Date:** 26 Nov 2026

## 1. What was found

- The CapyCourse Excel file has **no timetable**: it records lessons only afterwards (date, student, kind, sessions,
  price, teacher's pay, paid into, note). The reference site has a weekly schedule, today's lessons, lessons not
  reported yet, and a lesson report (topic, notes, homework, attendance).
- You asked for: tutors manage their teaching schedule and confirm attendance; students confirm their lessons.

## 2. The proposal (being built now)

- Each student gets **weekly times** (for example Monday and Thursday 16:00, 60 minutes, Indonesia time). The app
  makes the lessons from them, 4 weeks ahead.
- A lesson can be **moved** (another day or time) or **cancelled** by the admin tutor; extra lessons can be added.
- **Students** see their coming lessons and tap **I'll be there** or **I can't come**.
- **Tutors** see their week and today, and **report** each lesson: attendance, sessions (1, or 2 for a 2-hour lesson,
  like Excel), topic, notes, homework. Lessons not reported yet are listed.
- Every time shows in the person's own time zone (GMT+7 or GMT+8).

## 3. Questions

### Q1. A student was absent. Does that lesson count (for the bill and the tutor's pay, milestones 3–4)?

- **a)** Only lessons marked **Present** count. Absent and Excused don't. *(recommended: built like this)*
- **b)** **Absent** (no notice) counts; **Excused** (told in time) doesn't.
- **c)** Every reported lesson counts.

**Answer:**a)

### Q2. A student taps "I can't come". What happens?

- **a)** The lesson stays, marked **Can't come** for the tutor and you; you move or cancel it. *(recommended: built
  like this)*
- **b)** The lesson is cancelled automatically.

**Answer:**a)

### Q3. How far ahead should the schedule be made?

- **a)** 4 weeks. *(recommended: built like this)*
- **b)** 8 weeks.
- **c)** The rest of the month only.

**Answer:**a)
