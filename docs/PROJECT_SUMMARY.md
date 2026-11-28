# Capy Course Manager: what has been built so far (version 0.13)

**Date:** 28 Nov 2026 · **For:** the owner, and whoever continues this project after it is migrated.
**Status:** everything below runs on the owner's PC (`start.bat` → http://127.0.0.1:5055). Nothing is online: no
hosting, no Vercel. The step-by-step use of every function is in the user guide inside the app (Help → User guide,
37 parts, English and Indonesian); this file says what each function does and its rules, in one place.

## Contents

1. [The app in short](#1-the-app-in-short)
2. [Who uses it, and who sees what](#2-who-uses-it-and-who-sees-what)
3. [The functions, area by area](#3-the-functions-area-by-area)
4. [The updated Excel copy: every sheet and block](#4-the-updated-excel-copy-every-sheet-and-block)
5. [The important change of 0.13: each student's currency](#5-the-important-change-of-013-each-students-currency)
6. [How it is built (for the migration)](#6-how-it-is-built-for-the-migration)
7. [The owner's rules that every change must follow](#7-the-owners-rules-that-every-change-must-follow)
8. [The backlog: everything the owner put aside](#8-the-backlog-everything-the-owner-put-aside)
9. [What the owner still has to do](#9-what-the-owner-still-has-to-do)
10. [Versions and milestones](#10-versions-and-milestones)

---

## 1. The app in short

- **What it is:** the school management app of Capy Course (Capy Language Course). It covers:
  - tutors, students and their courses, with course rates;
  - the weekly schedule and lessons, with attendance and lesson reports;
  - students paying before the lesson (photo of the transfer), checked by the admin tutor;
  - tutors' pay with the salary slip in two languages;
  - Finance: revenue, tutor fees, gross profit, operating expenses, net income, cash, receivables and bank balances;
  - WhatsApp messages: payment reminders, lesson reports, monthly reports, invitations;
  - free slots and each tutor's weekly load;
  - the monthly student report (A4, PDF);
  - Learning: a syllabus, materials and tasks per student course.
- **One Excel file, always up to date:** everything the app knows is written into **one updated copy** of the
  owner's CapyCourse workbook, checked before it is handed out (part 4). The owner's own workbook is never changed.
- **The same rules as the Excel:** prices, admin fees, tutor fees, salaries and the money figures are worked out with
  the rules of the owner's CapyCourse Excel (`capy/money.py` `terms()`, `docs/studies/CAPYCOURSE_EXCEL_STUDY.md`),
  and checked against the Excel's own results in the installed Excel.
- **Languages and currencies:** every page in English or Indonesian (each person chooses); amounts in rupiah or NT
  dollars with the other currency small underneath, at the day's exchange rate (free ExchangeRate-API).
- **Real data:** the owner's real CapyCourse data is in the app's database on this PC (imported from the workbook:
  about 18 tutors, 163 students, 217 courses, the 2026 tutors' pay). Tests and screenshots use made-up data only.

## 2. Who uses it, and who sees what

| Role | Who | Sees and does |
|---|---|---|
| **Admin tutor** | the owner | everything: all people, prices, payments, pay, Finance, settings, data, the Excel copy |
| **Tutor** | each tutor | their own students (subject, class type, their own fee, phone; no prices, admin fees, e-mail, address or notes), their lessons (also as a substitute), reporting, their pay and slips, Learning for the courses they teach, their teaching hours |
| **Student** | each student; **the parents use the same student account** (no parent accounts, owner's rule) | their own lessons, answering coming / can't come, paying, their monthly reports, My learning (handing in tasks) |

- **Signing in:** everyone has an 8-character sign-in code. The first time they type only the code and choose a
  password (at least 8 characters). Tutors may also use their e-mail.
- **Safety:**
  - after 5 wrong passwords an account waits 15 minutes;
  - after 20 wrong sign-ins from one device, that device waits 15 minutes;
  - a page someone may not see says "Not for your account";
  - every form is protected (CSRF), and every change is in the change log (who, when, what).
- **Sign out:** at the bottom of the side menu on a PC, at the top right on a phone.

## 3. The functions, area by area

Every change in the app works the same way (guide part 6): **fill in → Preview (before → after) → Save → Undo** in the
green message. Nothing is saved without the preview, and if someone changed the record meanwhile, the app stops and
asks to look again. Nothing is ever deleted for good: removing hides, stopping keeps the history.

### 3.1 Home (part 2)

- **What it is:** the first page after signing in, different for each role, with tiles that open their details.
- **Admin tutor:** active students, students on break, active tutors, students without a tutor, each tutor's number
  of students, proofs to check, lessons students can't come to, earlier months of salary still to pay, overdue
  students, the self-check card.
- **Tutor:** today's lessons, lessons to report, their students, this week's load, tasks to score, their pay this
  month.
- **Student:** their course and price per session, coming lessons to answer, Pay now, tasks to do, learning progress.

### 3.2 Students (part 3)

- **What it is:** the list of all students (people), each with their courses: subject, class type, tutor, and
  **NTD** when the course is paid in NT dollars. Chips: All, Active, On break, Stopped, and a search box.
- **A student's page:** every course with its price per session, admin fee, tutor's fee (worked out), **currency**
  (IDR / NTD), status, start date, weekly times, and the buttons Edit, Monthly report, Learning, Invite.
- **Adding:** Add student (name, contact) → then Add course: tutor, subject, class type, price, admin fee, currency,
  status.
- **Rules:**
  - nothing is deleted: a course is set to Stopped; a student whose courses are all stopped can't sign in;
  - empty subject = the tutor's course; empty price = the course rate; empty admin fee = the rules of part 3.4;
  - one student can have several courses, each with its own tutor (part 3.6).

### 3.3 Tutors (part 4)

- **What it is:** the list of tutors with their courses, number of students, start date and active or not; each
  tutor's page has their bank details, sign-in code, students, teaching hours and Invite.
- **Rules:** tutors are never deleted (untick Active). **Admin fee free** means no admin fee is kept from their
  lessons.

### 3.4 Course rates and the tutor's fee (part 5)

- **What it is:** the usual price and admin fee per subject and class type (e.g. English · Kids).
- **The tutor's fee per session** = price − admin fee, worked out by itself.
- **Which admin fee counts:**
  1. the student's own;
  2. else the course rate's;
  3. else 0 for an admin-fee-free tutor;
  4. else the default admin fee in Settings.
- **Currency:** a student who pays in NTD has their own price and admin fee in NTD (times the rate); course rates
  are always rupiah.

### 3.5 Schedule, weekly times and lessons (part 11)

- **Weekly times:** each student course has weekly times (e.g. every Monday and Thursday at 16:00, 60 minutes, in
  GMT+7 or GMT+8). The app makes the lessons from them, 4 weeks ahead.
- **Schedule:** the week with every lesson and its state (planned, student comes, can't come, to report, present,
  absent, cancelled). ‹ › or the calendar to jump to any week; the admin tutor can pick one tutor.
- **One lesson:** move or cancel it, give it a substitute, or add an extra lesson.
- **Rules:**
  - times show in each person's own time zone;
  - a student on break or stopped gets no new lessons;
  - changing a weekly time changes only the coming lessons nobody touched; reported, answered or moved lessons stay;
  - a moved lesson is never made again on its old day.

### 3.6 Several courses, switching tutor, substitutes (part 14)

- **Another course:** the student's page → Add course.
- **Switch for good:** Edit course → the new tutor; the coming untouched lessons move to the new tutor.
- **A substitute for one lesson:** the lesson → Move or cancel → Tutor. The substitute sees and reports it; it shows
  "Substitute for …"; their own admin-fee-free setting is used for the fee.

### 3.7 Reporting a lesson (part 12)

- **What it is:** after a lesson the tutor writes down:
  - attendance: present, absent or excused;
  - sessions: 1, or 2 for a 2-hour lesson, like the Excel;
  - topic, notes (private) and homework;
  - **Unit taught** (optional, from the student's syllabus).
- **To report** lists lessons that took place without a report.
- **Rules:**
  - a tutor reports only their own lessons; the admin tutor can report every lesson;
  - only **Present** lessons count for the bill and the tutor's pay;
  - the lesson page shows the tutor's pay for it.

### 3.8 Coming or not (students, part 13)

- **What it is:** students answer **I'll be there** / **I can't come** for coming lessons; the tutor and the admin
  tutor see it; "can't come" is listed on the admin tutor's Home.
- **Rules:** the answer can change until the lesson starts; "can't come" does not cancel by itself.

### 3.9 Paying before the lesson, and checking proofs (parts 15, 16, 17)

- **Paying (students):** Pay → tick the lessons → the amount and the accounts to pay into → send a photo or PDF of
  the transfer.
  - Only lessons that haven't started; photos are made smaller; at most 5 MB; JPG, PNG or PDF; a 2-hour lesson is 2
    sessions.
  - Owed lessons that already took place can be paid too (marked "already took place").
- **Checking (admin tutor):** Payments lists the proofs with the photo, amount and lessons → choose **Paid into**
  (the app never picks an account) → Accept, or Reject with a reason. Undo right away, or later "Back to 'To check'".
  A payment by WhatsApp: the lesson → Mark as paid / not paid.
- **No show · not paid:** a lesson still not paid when it starts shows this to the student and the tutor, and counts
  0 (from the start, a number of hours before, or off: Settings → Payment settings).
- **E-mail for each new proof:** sent free through the owner's own Gmail (app password only in `.env` on this PC);
  it holds only the student's name and the amount. The app works without it.

### 3.10 Payment accounts and bank balances (part 19, Finance part 3.13)

- **What it is:** the accounts students pay into: name, bank, account number, holder, currency (IDR / NTD), shown to
  students or not, and a **starting balance with its date**.
- **Rules:**
  - an account without bank and number is not shown to students;
  - a removed account stays in the past payments and can be restored;
  - account numbers show as dots (eye button).
- **The current balance of each account** = the starting balance from the bank on its date + total deposits after
  that date (cash received into the account) − total withdrawals (salaries and operating expenses paid from it).
  Without a starting balance the app counts from 0 on the start date, which is **not** the bank's balance, and
  Finance says so.
- **In the Excel:** accounts in Setup AV:AZ, starting balances in Setup BH:BJ; typed there, they come back with the
  next import.

### 3.11 Tutors' pay, bonus, correction, salary payment, slip (parts 21–24)

- **Tutors' pay:** every tutor of the month with sessions, salary, paid, still to pay and a status (Not paid, Partly
  paid, Paid). A month chooser with dots: red = salary still to pay, green = all paid, grey = before the start date.
- **Check and pay** (one tutor's month, in steps):
  1. how the salary is made (lessons, bonuses, corrections);
  2. one line per student as on the slip, with whether the students paid those lessons;
  3. every lesson and row that counts;
  4. the salary payments, and at the bottom **Pay this salary**, with a checklist first.
- **The rules, as in the Excel:**
  - only Present lessons count: sessions × (price − admin fee);
  - rows typed in the Excel count with the Excel's rules (blank sessions = 1; a bonus counts its amount; a typed
    teacher's pay wins);
  - NTD prices for an NTD student;
  - months before the start date show their salary, but nothing counts as still to pay;
  - Excel rows are never changed in the app: fix them with a Correction.
- **Bonus / Correction / Salary payment:**
  - a bonus is an amount;
  - a correction is + or − sessions of a student, or an amount, always with a reason;
  - a salary payment is what was paid, when, and from which account;
  - only the admin tutor adds them; a salary payment only from a tutor's month after its review, with a warning when
    it is more than still to pay;
  - everything goes into the Excel copy.
- **The salary slip:** the Excel's "SLIP GAJI TUTOR", in English or Indonesian, A4 (Print / save as PDF):
  - the top: logo, school, slip number CC-year-month-TUTOR, tutor, period, course, payment status ("Paid Rp … of
    Rp …");
  - one line per student (sessions, fee per session, total), the bonuses, total sessions, total income in Rp and
    NTD;
  - bank details, "Hormat kami", who signs, the footer.

  The account number shows as dots on screen and in full on paper.
- **My pay (tutors):** a tutor's own months, payments (not from which account) and slips.

### 3.12 Brand and salary slip layout (parts 26, 27)

- **Brand:**
  - **Logo:** JPG, PNG or WEBP, at most 5 MB; checked to be a real picture, turned upright, photo data removed,
    512 px; old logos are kept for Undo.
  - **Names and words:** the school name (slip, Excel Setup AC8), the app name (every page, the browser tab), a
    tagline and a contact line.
  - **Colour:** the main colour, checked for easy reading in light and dark.
  - **App address** (for invitations, once online).
- **Slip layout:** the order of the slip's parts (drag ⠿ or ↑ ↓), which parts show, which brand parts are at the
  top, the logo's place (right, left, none) and size, the brand colour on or off, and the titles in both languages.
  A live sample slip, Preview, Undo. The Excel copy's slip follows the same layout.

### 3.13 Finance (part 31; only the admin tutor)

- **Layout:** one area with tabs and one shared period (Month | Year, ‹ › or the calendar; the period stays when
  changing tabs). Finance words with the RECORDS word under each line (map: `docs/FINANCE_TERMS.md`).
- **Overview:**
  - **first the bank balances:** the total current balance and one card per account (an account without a starting
    balance is marked, with a note on how to type it);
  - four key figures: Revenue, Cash received, Outstanding, Net income;
  - the **income statement**: Revenue − Tutor fees = Gross profit − Operating expenses = Net income (Year: 12 months
    side by side);
  - the operating figures: sessions, active tutors and students, salaries paid and payable, prepaid, unpaid
    no-shows.

  Every figure opens its details.
- **Revenue:** by kind (lessons, bonuses, corrections), by tutor, by subject, by student, and Transactions (every row
  with price, tutor fee, app or Excel).
- **Receivables:** what each student still owes, by age (0–7, 8–30, over 30 days), for the period or all open items;
  a button to the payment reminders.
- **Expenses:** part 3.14.
- **Cash & accounts:**
  - **first each account** like the owner's BANK ACCOUNT sheet: Starting balance (date) + Total deposits − Total
    withdrawals (salaries · expenses) = Current balance, and the total;
  - **the balance at the end of each month** of the year, in the account's currency (— before the starting date and
    for months still to come);
  - then cash received per account, every payment, and the prepaid lessons.
- **The rules:**
  - **Revenue** = lessons that took place (Present, or a lesson row in the Excel): sessions × price;
  - a lesson paid before it takes place is **prepaid** and becomes revenue in its month;
  - **Tutor fees** = Teachers' pay (bonuses included); **Gross profit** = revenue − tutor fees (CapyCourse keeps);
  - **Cash received** = payments accepted and Received ✓ in the Excel;
  - **Outstanding** = lessons from the start date not paid;
  - practice data is counted with a note until it is removed;
  - the import checks the figures against RECORDS rows 114–117.

### 3.14 Operating expenses and net income (part 34)

- **What it is:** what Capy Course spends: date, category, what for, amount, paid from (an account, or empty for
  cash), note.
  - Default categories: Rent, Internet & phone, Teaching materials, Marketing, Transport, Bank fees, Other.
  - The categories are a list in Settings.
- **Rules:**
  - an amount paid from an NTD account is in NTD and counted in rupiah at the day's rate;
  - Net income = gross profit − operating expenses (red below 0);
  - Remove hides an expense, Undo brings it back.
- **In the Excel:** the typed sheet CAPY EXPENSES (rows typed there come into the app on import, never twice) and
  CAPY FINANCE parts 2 and 6.

### 3.15 WhatsApp messages: reminders, the payment rule, lesson reports, invitations (parts 30, 32, 33)

- **Free:** every message is a WhatsApp link (no message service); nothing is sent by itself.
- **Payment reminders** (Payments → Reminders):
  - one card per student with their lessons, the amount and the kind: 3 days before, on the day, 3 / 7 / 14 days
    late;
  - a ready message in the student's language → Mark as sent (Undo);
  - each lesson gets each reminder once; "Owe, nothing due today" lists the others.
- **The payment rule:** when lessons are still owed for more than 3 / 7 / 14 / 30 days:
  - **Keep teaching;**
  - **Warn:** a red notice for the student, "Payment overdue" for the tutor, a count on the admin's Home;
  - **Pause lessons:** the same, and the coming lessons are paused; they come back by themselves once paid.

  In the Excel: Setup AC23–AC25 and CAPY FINANCE part 7.
- **Share a lesson report:** the reported lesson → Share with student. It sends date, subject, tutor, attendance,
  topic and homework; the notes stay private. The lesson shows "Shared with student".
- **Invite:** a ready message per tutor or student in their language: the app address, their sign-in code, how to
  choose a password and install the app. A 0812… number becomes +62 812….

### 3.16 Free slots and weekly load (part 35)

- **Teaching hours:** per tutor, per weekday, from–until, with a time zone; tutors add their own in Profile.
- **Free slots** (Schedule → Free slots): per tutor the free times of the week (teaching hours minus lessons, pieces
  of at least 30 minutes) and the load ("24 of 30 hours", green / orange / red) against the healthy hours per week
  (Settings, starts at 30). Filter by subject.
- **Rules:**
  - "until" before "from" means past midnight;
  - substitutes count, cancelled lessons don't;
  - nothing is blocked: a weekly time outside the hours or over the limit only gets a note.
- **In the Excel:** Setup BB:BF and AC26 (typed there, they come back on import).

### 3.17 Monthly student report (part 36)

- **What it is:** one A4 page per student and month, in the slip's brand look, in English or Indonesian:
  - courses and attendance (present / absent / excused, sessions);
  - every reported lesson (date, subject, tutor, attendance, topic with the unit, homework);
  - the units covered, each course's syllabus progress, the month's tasks with scores and the average;
  - the month's payments (revenue, paid, outstanding), which can be switched off.
- **Using it:** Print / save as PDF. **Share (WhatsApp)** marks the month "shared on" (Undo). Students → Monthly
  reports lists every student of the month, with "Not shared yet".
- **Rules:**
  - only reported lessons count;
  - notes stay private;
  - a tutor sees only their students and their lessons, without payments;
  - a student sees their own under My monthly reports.

### 3.18 Learning: syllabus, materials, tasks (part 37)

- **What it is:** a Learning page for every student course (the student's page → Learning), with three tabs.
- **Syllabus:**
  - the student's own list of units in order: add, edit, remove (Undo), move ↑ ↓;
  - **Copy from another student** copies their units and materials; the two lists are separate afterwards;
  - a unit is **done** only when a lesson report names it (Unit taught), with the dates taught;
  - "3 of 12 units done" shows as a bar.
- **Materials:** links only (Google Drive, YouTube, websites; must start with https://), optionally per unit.
  Nothing is stored in the app.
- **Tasks:**
  - the tutor gives a task: title, what to do, due date, unit, link;
  - the student hands it in: done, a note, a link to their work;
  - the tutor scores it **0–100** (whole numbers) with a comment;
  - states: To do, Late, Handed in, Scored; the course shows the average score;
  - after scoring, the student can't change it.
- **Where else:**
  - Homes: "Tasks to score" (admin, tutors), "Tasks to do" (students);
  - the student menu: My learning;
  - the monthly report.
- **Rules:** a tutor changes only the courses they teach; a student only sees their own and hands tasks in.

### 3.19 Profile, Settings, the change log (parts 9, 10)

- **Profile:**
  - language (English / Indonesian), currency (rupiah / NT dollars), time zone (GMT+7 / GMT+8), screen (light /
    dark / automatic);
  - the password;
  - teaching hours (tutors);
  - installing on the phone;
  - on a phone, the More list of the other pages.
- **Settings:**
  - Brand and Salary slip layout;
  - School details: default admin fee, start date, slip footer in Indonesian and English, who signs, healthy hours;
  - Payment settings: e-mail for proofs, no-show rule, payment rule and reminders;
  - Payment accounts and Expense categories;
  - Self-check.

  Private details show as dots. Below: the **change log** (when, who, what).

### 3.20 Data: import, the Excel copy, backups, practice data (parts 7, 8, 18, 20)

- **Import from the CapyCourse Excel:**
  - **How:** Data → choose the downloaded copy of the workbook → preview (new / update / no change) → Import now.
  - **What it brings in:**
    - tutors, tutor courses, students (with their currency, part 5), course rates and settings;
    - the tutors' pay of the workbook's year (lesson rows, bonuses, corrections, salary payments);
    - accounts, starting balances, teaching hours and expenses typed in the Excel.
  - **Rules:**
    - it reads only typed (blue) columns and never changes the Excel;
    - a safety copy is made first;
    - tutors and students are never deleted;
    - the year's pay rows follow the Excel exactly, and rows the app wrote are not read twice;
    - the preview checks the app's salary per tutor per month against the Excel's own summary.
- **Download updated Excel** (only on the Data page, only for the admin tutor): part 4.
  - The switch **Include the practice data** gives a separate `…_practice.xlsx` marked PRACTICE COPY.
  - `update_excel.bat` does the same on the PC and must say **CHECK OK**.
- **Backups:**
  - Download backup saves all the app's data in one file; Restore puts one back;
  - a safety copy (checkpoint) is made before every import, restore and practice data change.
- **Practice data:** made-up tutors and students with lessons, reports, proofs, a bonus, a correction, a salary
  payment, expenses, teaching hours, a monthly report shared, and a syllabus with materials and tasks in every state.
  - They carry a Practice badge; two practice sign-ins have the password practice123.
  - **Data → Remove practice data** deletes exactly them (after a safety copy).
  - They never go into the real Excel copy.

### 3.21 Phone install, offline page, the daily self-check (parts 28, 29)

- **Install:** the app installs on the phone's home screen with the logo, once it is online on https; without
  internet it shows "You are offline". Nothing private is kept on the phone.
- **Self-check, once a day:** does the database answer, is today's exchange rate there, are lessons made a week
  ahead, are the free limits below 80 %? Something wrong: a red card on the admin's Home and one e-mail per problem.

### 3.22 Help and What's new

- **User guide:** inside the app (37 parts, the same order of what / how / rules / example, in both languages).
- **What's new:** the version log, newest first; the version shows at the bottom of every page.

## 4. The updated Excel copy: every sheet and block

The copy is made from the last imported workbook. The file is edited from the inside (never re-saved by a library,
so dropdowns, formulas and charts stay); only typed columns are written; Excel recalculates when it is opened. The
copy is **checked** before it is handed out (`excel_export.verify`):
- only the allowed parts changed;
- dropdowns and formulas are kept;
- every typed value equals the app;
- the app's sheets are complete.

Only the newest copy stays in `excel/exports/`.

| Sheet / block | What the app writes | Typed there, comes back on import? |
|---|---|---|
| CAPYCOURSE SETUP A:J (teachers), AQ:AR (teacher courses), P:W (students), AK:AN (course rates), AC6–AC26 (settings) | tutors, students and courses, rates, settings (AC18 English slip footer, AC19 / AC20 slip titles, AC21 tagline, AC22 contact, AC23–AC25 payment rule and reminders, AC26 healthy hours) | yes |
| **Setup AA "Currency of S and T (IDR / NTD)"** (0.13) | each student course's currency, **with a dropdown IDR / NTD** | yes |
| Setup AV:AZ (payment accounts), BB:BF (teaching hours), BH:BJ (starting balances) | accounts, hours, starting balances with dates | yes |
| CAPYCOURSE LESSONS (tutor areas) | every lesson reported Present (paid into, Received ✓), bonuses and corrections, each marked "App #…" so never twice | the owner's own rows, yes |
| CAPYCOURSE RECORDS (salary payments U:Z) | salary payments made in the app | yes |
| RECORDS M (price used), N (admin fee) | (0.13) the NTD conversion follows the student's currency (part 5) | — |
| CAPYCOURSE SLIP | the language choice (H7), the slip layout (order, hidden parts below the print area, logo, colour, titles); (0.13) the "(NTD)" lines follow the student's currency | H3 / H4 / H7 stay the owner's |
| **CAPY FINANCE** (app sheet) | 1 ACCOUNT BALANCES (starting balance, total deposits, total withdrawals, current balance, the total, the balance at the end of each month), 2 income statement per month, 3 revenue by subject, 4 by student, 5 receivables, 6 operating expenses by category, 7 from the app (prepaid, no-shows, reminders, the payment rule). Figures are **formulas** on RECORDS and CAPY EXPENSES, the app's numbers as their starting values | — |
| **CAPY EXPENSES** (typed app sheet) | every operating expense of the year, dropdowns for category and account | yes |
| **CAPY LESSON REPORTS** (app sheet) | every reported lesson (no private notes) with its unit, per student per month, SYLLABUS UNITS, SYLLABUS PROGRESS, TASKS AND SCORES (formulas) | — |
| **WORKFLOW** (0.13) | below the owner's own lines (kept word for word): explanations F–K of the newer sheets and blocks, and steps 5–9 with the app, in Indonesian; the app's lines are marked in the hidden column D so a copy of a copy never adds them twice | the owner's lines stay theirs |
| HOW TO START, YEAR, CURRENCY, BANK ACCOUNT | **untouched**: they come from the Financial Management file. BANK ACCOUNT's balance formulas show #REF! because its month sheets are not in this file; linking it belongs to Financial Plan Automation (later). The CapyCourse balances are in CAPY FINANCE part 1 | — |

**Checked in the installed Excel** (real copy, read only, 28 Nov 2026): all 559 formula cells of the app's sheets
equal the app; RECORDS M:O (2,627 rows) have no error; the slip has no error. The one known difference is in
*revenue by subject* for a substitute's lesson (RECORDS takes the substitute's subject; totals are equal), documented
in `docs/FINANCE_TERMS.md` §5.

## 5. The important change of 0.13: each student's currency

- **Why (owner, 28 Nov 2026):** one group class is based in Taiwan and pays in **NTD**, unlike the others, who pay
  in IDR. The Setup student table had no currency column, so:
  - the Excel decided "NTD or not" **for each lesson row** from the account it was paid into (Setup AC17, the NTD
    account), in RECORDS M (price used), N (admin fee) and the slip;
  - the app guessed it on import (NTD when most lessons were paid into the NTD account).
- **What changed:**
  1. **Setup column AA** "Currency of S and T (IDR / NTD)" next to the student table, with a **dropdown** (IDR /
     NTD). It was the only free column there; no column was inserted, because that would shift the owner's
     formulas. S (price) and T (admin fee) are in this currency.
  2. **The app writes it** from each course's currency, and **reads it back** on import. An empty AA is still
     guessed the old way.
  3. **RECORDS M6 and N6 and SLIP B15** now convert with the rate (Setup AC16) when the student's AA is **NTD**,
     not when it is IDR. Only when AA is empty do they use the old rule (paid into the NTD account). Each rule is
     changed once; a copy of a copy is not changed again, and the check fails if any rule is left on the old way.
  4. **The price the app writes into a lesson row** is now needed only for a substitute's lesson, in the course's
     own currency. An NTD course paid into a rupiah account is now converted by the Excel itself (this was a known
     difference before).
  5. **The web app** shows the currency in the students list (an NTD badge), on the student's page ("the price and
     admin fee are in this currency"), and in the course form (IDR / NTD).
- **Checked:** 1 student course marked NTD, 216 IDR; the Excel's numbers still equal the app's (559 of 559); no
  error in RECORDS or the slip.
- **To change it later:** in the app, Students → the student → Edit course → Currency; or in the Excel, Setup AA →
  the dropdown, then import that copy.

## 6. How it is built (for the migration)

- **Code:** Python 3.12 and Flask. Locally SQLite (`data/capy.sqlite3`); online it is built for Postgres (Neon) via
  `DATABASE_URL`, but nothing is online.
  - **Style and texts:** one stylesheet `capy/static/app.css`; texts in `capy/i18n/en.json` + `id.json` (the same
    keys, checked by a test).
  - **Pages:** `capy/templates/`; the menu is defined once in `_nav.html`.
  - **The edit engine:** `capy/edit.py` (preview, save, read-back check, change log, Undo, who may edit).
  - **The money rules:** `capy/money.py`, `tutor_pay.py`, `money_overview.py`.
  - **The Excel:** `excel_export.py` (the copy and its check), `excel_money.py`, `excel_reports.py`,
    `excel_expenses.py`, `excel_slip.py`, `excel_workflow.py`; the import is `importer.py`.
  - **The rest:** `learning.py`, `monthly_report.py`, `practice.py`, `backup.py`.
- **Folders:**
  - `capy/` the app; `tests/` (135 automatic tests, made-up data only); `scripts/`;
  - `docs/` (plan, milestones, issues, decisions, settings, accounts, studies, archive, this file);
  - private, **never committed or uploaded** (`.gitignore`): `data/` (the database), `excel/` (the owner's workbook and
    the copies), `materials/`, `.env` (secrets);
  - rebuilt on a new PC, not committed: `.venv/` (Python libraries, `requirements.txt` with fixed versions) and
    `.tools/` (portable git).
- **Double-click files:**
  - `start.bat` (the app on 127.0.0.1:5055), `test.bat`;
  - `update_excel.bat` (the updated copy + CHECK OK);
  - `release.bat` (tests → privacy check `scripts/check_private.py` → saves the version in git → uploads when
    GitHub is connected);
  - `github_signin.bat` (the one-time GitHub sign-in with a token, `docs/GITHUB_SIGNIN_EXPLAINED.md`).
- **Moving to another PC:**
  1. Copy the whole folder, including the private `data/` and `excel/`, by hand; they are not on GitHub.
  2. Make the `.venv` again from `requirements.txt` and put portable git in `.tools/`; nothing is installed in Windows.
  3. Run `test.bat`, then `start.bat`.
- **Free services only:** the ExchangeRate-API free plan, Gmail for e-mails, WhatsApp links. Prepared, not used yet:
  Vercel Hobby and Neon (`docs/ACCOUNTS.md`, `docs/ONLINE_STORAGE_EXPLAINED.md`).

## 7. The owner's rules that every change must follow

From `CLAUDE.md`, `CLAUDE-Ansell.md` (v2.4) and the decisions log:

- **Never change Windows:**
  - nothing installed in Windows, no PATH or registry change;
  - Python libraries only in `.venv`, tools only in `.tools`;
  - the PC is never a server.
- **Money and accounts:**
  - only free services;
  - the Vercel Hobby plan only while use is non-commercial.
- **Privacy:**
  - personal data stays in the app's database and the owner's files;
  - never in chat, logs, docs, tests or commits; tests and screenshots use made-up data.
- **The Excel:**
  - **The Excel copy is never left behind:** every change also goes into the updated Excel copy and its check, and
    `update_excel.bat` must say CHECK OK after every build.
  - Never re-save a workbook with a library; never change the owner's own workbook.
  - **One Excel file, one place:** everything for Excel goes into the one updated copy, downloaded only on the Data
    page, only by the admin tutor. No other Excel / CSV download anywhere.
  - The app lets people type only what the Excel lets them type; automatic columns use the Excel's rules.
  - Practice data never goes into the real Excel copy.
- **Words:**
  - finance terms in the Finance area and the Excel, the owner's RECORDS / SETUP / LESSONS words kept;
  - `docs/FINANCE_TERMS.md` kept current (the owner will move the export into the Financial Management Excel of the
    Financial Plan Automation project later).
- **Other projects:** Financial Plan Automation is read only, and only its CapyCourse part. The reference site is
  never copied (name, look, texts).
- **The way of working:**
  - study and ask first;
  - plain words, click-by-click steps;
  - one milestone at a time, then stop for the owner's check;
  - preview before saving, Undo, never bulk-delete;
  - a safety copy before big data changes;
  - UI patterns: examples in fields, switches, chips, lists with add / edit / remove;
  - a jump-to picker on month / week pages; no money or status button without its review on screen.
- **Releases:** no commits or pushes until the owner says the build is done (`release.bat` saves locally).

## 8. The backlog: everything the owner put aside

| # | Item | Where it came from | Notes |
|---|---|---|---|
| B1 | **Sign-up form for new students** (N4): a public page with their details, days, times, subject, trial lesson; the admin tutor accepts or rejects | Next-milestone study (N4); moved to the backlog 28 Nov 2026 | needs the app online (a public page) |
| B2 | **Google sign-in and Google Calendar sync** (was milestone 11; N8) | Next-milestone study; moved to the backlog 28 Nov 2026 | needs the app online and a Google setup by the owner |
| B3 | **Going online** (version 1.0): Vercel Hobby, the Neon database, a private store for payment photos, moving the data online, the app address (used by invitations, the phone install and the daily check at 06:00) | Milestone 5; on hold (owner, 27 Nov 2026) | only while use is non-commercial (Vercel Hobby terms); the storage plan: `docs/ONLINE_STORAGE_EXPLAINED.md` |
| B4 | **Uploading to GitHub** | On hold since 27 Nov 2026; the owner will push now, without the backlog and the online features | steps: `docs/GITHUB_SIGNIN_EXPLAINED.md` (private repository `capy-course-manager`, a fine-grained token, `github_signin.bat`) |
| B5 | **Joining the CapyCourse Excel file and the control panel, with duplicate prevention** (detect or prevent a record typed twice and tell the owner) | Brief Q11a (owner, 25 Nov 2026) | belongs to Financial Plan Automation |
| B6 | **Moving the updated Excel export into the Financial Management Excel**, and linking its BANK ACCOUNT sheet (now #REF! in this file) | Owner, 27 Nov 2026; WORKFLOW line J | in Financial Plan Automation; word map and settings in `docs/FINANCE_TERMS.md` §3 |
| B7 | **A getting-started tour** (a few steps with skip / start) | Reference study U13, "planned after the main features" | not started |
| B8 | **A link or QRIS code with the payment details** for students | Reference study U4, "later if wanted" | not started |
| B9 | **A PDF recap download** of figures | Reference study U12, "PDF later" | must respect "one Excel file, one place": a PDF, not a second Excel |

**Not to be built (out of scope, owner's brief):** AI tools (cost money), a public tutor directory or marketplace,
personality tests, certificates, Indonesian school-book lists, paid plans, paid WhatsApp / SMS / card-payment
services, and anything for parents separately (parents use the student's account).

## 9. What the owner still has to do

1. **Type the starting balance of each bank account:** Settings → Payment accounts → Edit → the balance the bank
   shows and its date → Preview → Save. None of the three accounts has one yet, so Finance counts from 0 on the start
   date and warns about it.
2. **Check versions 0.12 (Learning) and 0.13 (balances, currency, WORKFLOW)** with the lists in
   `docs/milestones/M10_LEARNING.md` and `docs/milestones/M11_BALANCES_AND_CURRENCY.md`. Milestones 1–3 are still
   marked "built, waiting for review" in `docs/milestones/MILESTONES.md`; mark them done when you are satisfied.
3. **When you are ready to upload to GitHub:** follow `docs/GITHUB_SIGNIN_EXPLAINED.md` part 7 (about 3 minutes):
   - make the private repository and the token;
   - double-click `github_signin.bat` and paste the token (never in a chat);
   - from then on `release.bat` uploads each new version.

   The database, the Excel files, `materials/` and `.env` never go up.
4. **Before migrating:** copy the private folders (`data/`, `excel/`, `materials/`, `.env`) by hand to the new place;
   they are not on GitHub.

## 10. Versions and milestones

| Version | Date | What |
|---|---|---|
| 0.1–0.4 | 25–26 Nov 2026 | Foundation (people, courses, prices), schedule and lessons, paying before the lesson, several courses, the updated Excel copy |
| 0.5–0.6 | 27 Nov 2026 | Tutors' pay, bonus / correction / salary payment, the salary slip in two languages, brand, slip layout |
| 0.7 | 27 Nov 2026 | Safer sign-in, phone install, daily self-check, invitations (going online on hold) |
| 0.8 | 27 Nov 2026 | Money overview (later: Finance) and its Excel sheet |
| 0.9 | 27 Nov 2026 | WhatsApp payment reminders and the payment rule, sharing lesson reports, CAPY LESSON REPORTS |
| 0.10 | 27 Nov 2026 | Finance (finance terms, one area), operating expenses and net income, free slots and weekly load, opening balances, the practice copy of the Excel |
| 0.11 | 28 Nov 2026 | The monthly student report |
| 0.12 | 28 Nov 2026 | Learning: syllabus, materials, tasks |
| 0.13 | 28 Nov 2026 | Bank balances first (app and CAPY FINANCE part 1, month-end balances), each student's currency (Setup AA, dropdown; RECORDS and the slip follow it), the WORKFLOW sheet |

Details: `VERSION_LOG.md` (also in the app under What's new), `docs/milestones/`, `docs/ISSUES.md` (every problem
and how it was handled), `docs/DECISIONS.md` (every choice and why).
