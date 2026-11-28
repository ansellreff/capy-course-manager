# The CapyCourse Excel file, the reference site and the app: how they work together

**Date:** 26 Nov 2026 · Sources: your copy `excel/source/capycourse_source_2026-11-26.xlsx` (read only, layout and counts;
no names copied here), the CapyCourse part of Financial Plan Automation (read only), `docs/studies/REFERENCE_STUDY.md`.

---

## 1. What was found

### Your import

- At 19:07 the app showed the **preview** of your file, but **Import now** was not pressed, so nothing was saved yet.
  The preview page now has the button at the top too, and says plainly that nothing is saved yet.
- A dry run of the importer on your copy (nothing saved): **18 tutors** (12 active, 1 admin fee free, 1 with three
  courses), **217 students** (88 active, 129 not active), all tagged to a tutor, all with their own price and admin
  fee, 1 paying in NTD; 9 course rates; 5 settings; **no problems**.
- In your Excel, **Mandarin · Group has an admin fee of 5,000**; the app's starting value was 10,000 (from older
  notes). The import takes the Excel's 5,000.
- **38 student names appear under two or more tutors** in Excel (a student who changed tutor, or takes two courses);
  **5 of them are active under two tutors now**. In the app today each would become a separate person with their own
  sign-in (see Q1).

### What each one does today

✅ = has it · ◐ = partly · — = doesn't have it

| What | damping.asia | CapyCourse Excel | The app (0.2) |
|---|---|---|---|
| Tutors, students, course rates, settings | ✅ | ✅ (Setup) | ✅ (imported from Excel) |
| **CapyCourse money rules** (price − admin fee, admin-fee-free tutor, own admin fee, NTD students) | — | ✅ | ✅ (same rules) |
| Sign-in for **tutors** and **students / parents** | ✅ | — (only you, plus the WhatsApp bot) | ✅ |
| Student **status** active / on break / stopped | ✅ | ◐ (Active Yes / No) | ✅ |
| **Weekly timetable**, today's lessons, a week view | ✅ | — (lessons are typed afterwards) | ✅ |
| Lesson **report**: attendance, topic, notes, homework | ✅ | ◐ (date, sessions, note) | ✅ |
| Student **confirms** a coming lesson | — | — | ✅ |
| **Lessons not reported yet** | ✅ | — | ✅ |
| Lesson record for money: kind (Lesson / Bonus / Correction), sessions, price, paid into | — | ✅ (per teacher area) | ◐ (lessons + sessions; Bonus / Correction in milestone 4) |
| **Invoices / bills** to students (monthly or per lesson) | ✅ | — | milestone 3 |
| Student sends **payment proof** (photo), you check it | ✅ | — | milestone 3 |
| Payment **received** per lesson | ✅ (invoice paid) | ✅ (Received ✓ + day) | milestone 3 |
| **Reminders** (due soon, late) | ✅ (in-app, WhatsApp link) | — | later |
| **Teacher's pay** per lesson and per month | ◐ (sessions × rate) | ✅ | ◐ (per lesson; monthly in milestone 4) |
| **Bonus**, correction, **salary payments**, **still to pay** | — | ✅ | milestone 4 |
| **Salary slip** (Indonesian, logo, bank details, paid / not paid) | — | ✅ | milestone 4 |
| **Bank accounts** (Capycourse IDR / NTD balances, admin fee per account) | — | ✅ | — (stays in Excel) |
| Year summary, peaks, averages, **last year's history**, year change | ◐ (recap) | ✅ | — (stays in Excel) |
| Operating **expenses**, net income | ✅ | ◐ (other sheets of your file) | later / stays in Excel |
| Quick entry from **WhatsApp** (add a lesson, bonus, salary payment) | — | ✅ (the bot) | — |
| New-student **sign-up link**, trial class | ✅ | — | later |
| Learning **materials, tasks, grades**, progress report PDF | ✅ | — | later |
| Messages with parents, Google Calendar | ✅ | — | later |
| English / Indonesian, IDR / NTD, GMT+7 / GMT+8 | ◐ (3 languages, one currency) | ◐ (IDR, NTD shown) | ✅ |
| AI tools, public tutor directory, paid plans | ✅ | — | left out (cost money / not a marketplace) |

### In short: what damping.asia offers that the Excel file doesn't

1. **Sign-ins for tutors and students / parents**, so they do their own part.
2. A **timetable**: weekly times, today, the week, lessons not reported yet.
3. **Lesson reports** with attendance, topic, notes and homework.
4. **Invoices to students** and **payment proof** they upload themselves; **reminders**.
5. A **sign-up form** for new students; **materials, tasks, grades** and a progress report for parents.

And what the Excel file does that damping.asia doesn't: the **CapyCourse money rules**, bonuses and corrections,
**salary payments and still to pay**, the **salary slip**, the **bank account balances** in two currencies, the
**year history**, and quick entry from **WhatsApp**.

## 2. The proposal: each does what it is best at, every fact is typed once

| Part | Where it lives | Why |
|---|---|---|
| Things **people do**: timetable, attendance and reports by tutors, confirmations by students, invoices and payment proof | **The app** | Needs sign-ins for tutors and students, a phone screen, photos |
| The **money book**: teacher's pay per month, bonus, correction, salary payments, still to pay, salary slip, bank balances, history, year change | **The Excel file** (as today) | Already built, checked and used with the bot; nothing is rebuilt twice |
| **Tutors, students, course rates** | **Excel stays the master for now**; the app re-imports them any time (only what changed is updated) | One place to type; nothing breaks in the Excel |

**How they support each other (the link, milestone 6, moved earlier if you want):**

- A lesson the tutor reports as **Present** in the app goes into that tutor's area in **CAPYCOURSE LESSONS**,
  **only into the typed columns** (date, student, kind Lesson, sessions, price only when different, note), exactly
  the way the WhatsApp bot already writes lessons, with "Entered by: App · <tutor>".
- A payment proof you approve in the app (milestone 3) ticks **Received ✓** and **Received on** for those lessons.
- Every lesson has an **app number**; the link checks it before writing, so a lesson can never be written twice
  (your idea from the brief: prevent duplicates before they happen).
- Salary, slips and bank balances then keep working in Excel as today, now fed by the tutors' own reports: **you stop
  typing lessons by hand**.

**Where the link is built:** in the **Financial Plan Automation** project (its bot and control panel already write
these exact columns, with their own checks, safety copies and the layout check). This project then only hands over
the reported lessons. That is the safest way to "not break the existing one": the Excel is only changed by the
tools that already know it.

### Improvements to the Excel file (proposed, to be made in the Financial Plan Automation project)

| # | Change | Why | Risk |
|---|---|---|---|
| E1 | Students **Active**: allow **"Break"** next to Yes / No | The app has "on break"; Excel then agrees | Low: the bot already treats anything but "No" as active |
| E2 | **Entered by** shows **App · <tutor>** for lessons from the app | You see where each row came from, like "Bot · …" today | Low |
| E3 | A place for the **app's lesson number** in each teacher area (or in the Note) | Blocks a lesson being written twice | Medium: a new column changes the area width the bot reads; the Note is the safer first step |
| E4 | Contact details (phone, e-mail, address, parent) **stay in the app only** | Personal data in one place; the Excel stays a money book | None (no change) |

Nothing in the Excel is changed from this project.

## 3. Questions

### Q1. A student under two tutors (5 active now, 38 in total). How should the app see them?

- **a)** **One person, one sign-in, with several courses** (one per tutor / subject); the student sees all lessons
  together. *(recommended)*
- **b)** Separate students per tutor, each with their own sign-in (like the Excel rows).

**Answer:**a), I'm not sure about this but the admin tutor can assign and switch the student to a different tutor when needed right? because the logic is that sometimes some tutor might not be available at a certain times, and admin can call the substitute tutor to switch the originally assigned tutor. So please take note to this feature as well. 

### Q2. Which one is the master for tutors, students and course rates, for now?

- **a)** **The Excel file**, until the app is in real use; the app re-imports when you change something there.
  *(recommended)*
- **b)** The app, from now on; the Excel's Setup is updated from the app later.

**Answer:**a) refer excel file, but later when the change are made inside the webapp the data will be updated and can be exported back to the excel format. I will export the data on the webapp at the end of the month for my own accounting.

### Q3. How should reported lessons reach the Excel file?

- **a)** Built in the **Financial Plan Automation** project, with its bot / control panel tools; I write the
  handover plan for it. *(recommended)*
- **b)** This app writes into the Excel itself (it would need its own Microsoft sign-in and would repeat the bot's
  rules: more risk of breaking the Excel).
- **c)** A file you download from the app and paste into Excel (no automatic link; risk of pasting twice).

**Answer:**a) I'll go with your recommendation but please elaborate more to me first

### Q4. Which Excel improvements do you want (E1–E4 above)?

- **a)** E1, E2, E3 (Note first), E4. *(recommended)*
- **b)** Only some (write which).
- **c)** None for now.

**Answer:**a) All improvement looks good.

### Q5. Mandarin · Group admin fee

- **a)** **5,000**, as in the Excel now. *(recommended: the Excel is the master)*
- **b)** 10,000 (then change it in Excel too).

**Answer:**a) 10000 is the old version, I confirmed with the tutor it supposed to be 5000

### Q6. What next?

- **a)** **Milestone 3, money in**: invoices, payment proof, received; then milestone 4, pay and salary slip.
  *(recommended: the link can then carry lessons and payments at once)*
- **b)** The Excel link first (Q3), then money.

**Answer:**a) Go into plan mode and answer my question on Q3 then proceed

---

## 4. My review of your answers (26 Nov 2026)

**What I understood and did**

| Q | Your answer | Done |
|---|---|---|
| Q1 | One person, one sign-in, several courses; the admin tutor switches a student to another tutor and puts a substitute on a lesson | Built (0.3): courses per person; switch tutor (coming lessons follow); substitute per lesson (reports it, gets the fee) |
| Q2 | Excel stays the master for now; the app's changes go back out in the Excel format; you export at month end | Built: Data → **Download updated Excel** (and `update_excel.bat`) |
| Q3 | Build the link in Financial Plan Automation, but explain first | Explained below; this project stops at the exported copy (your answer, 26 Nov 2026) |
| Q4 | All improvements E1–E4 | In the copy: "Break" in the Active dropdown, Entered by "App · tutor", "App #number" in the Note, no contact details |
| Q5 | Mandarin · Group admin fee 5,000 | Imported from your Excel; the app's starting rate is 5,000 too |
| Q6 | Milestone 3 next | Built: pay before the lesson, as you described it |

**Q3 in plain words.** The app is the **classroom diary**; the Excel file is the **account book**. Tutors report the
lessons and you accept the payments in the app. The app then makes an **updated copy of the account book**: every
lesson reported Present goes into its tutor's area (only the columns you type in Excel), each with its own App number
so it can never be added twice, and with Paid into / Received ✓ once it is paid. A check (`update_excel.bat`) makes
sure the copy matches the app and that nothing else in the workbook changed. Later, in Financial Plan Automation, a
script of yours takes the newest copy into the real OneDrive file with that project's own checks.

**Handover note for Financial Plan Automation (for later, in that project's own window):**
1. The newest copy is `excel/exports/capycourse_export_<date>_<time>.xlsx` in this project.
2. Lessons from the app have Note "App #<number>" (never add one twice) and Entered by "App · <tutor>".
3. A **substitute** lesson is in the substitute's area; the Note says "substitute for <tutor>". The Excel's check says
   "student not tagged to this teacher" for it: allow it there.
4. Students' Active can now be **Break** (counts as active in the Excel's formulas, which only treat "No" as stopped).
5. Contact details are only in the app.
