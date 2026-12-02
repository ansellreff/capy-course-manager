# Capy Course Manager: what has been built so far (version 0.17)

**Date:** 1 Dec 2026 · **For:** the owner, and whoever continues this project after it is migrated.
**Status:** everything runs on the owner's PC (`start.bat` → http://127.0.0.1:5055). The app itself is not online: no
hosting, no Vercel. Since 0.17 it keeps one Excel file in the owner's shared OneDrive folder up to date by itself (G12). Step-by-step use of every
screen is in the user guide inside the app (menu *User guide*, 38 parts, English and Indonesian).

**Excel column letters in this file:** the letters are those of the workbook **as it was first studied**, the same
letters the code uses as names. Since 29 Nov 2026 the owner's workbook has three more Setup columns (Q:S), so every
Setup column right of P is **three places further right** in the real file, and RECORDS' salary payments gained a Slip
number column. The table in part 2.1a gives both letters; the WORKFLOW_CHANGE NOTE sheet of each copy names the
workbook's own letters.

## The outline

| Part | Subject | Answers |
|---|---|---|
| **1** | [The web app](#part-1-the-web-app) | What the app has: who uses it, and every function (what it does, how, rules, where it goes in the Excel), in 7 areas: A people and courses, B schedule and lessons, C payments, D tutors' pay, E Finance, F messages, reports and learning, G settings, data and safety |
| **2** | [The Excel file](#part-2-the-excel-file) | What the owner's CapyCourse workbook holds, the column letters then and now, and what the app adds to its updated copy |
| **3** | [How the web app and the Excel work together](#part-3-how-the-web-app-and-the-excel-work-together) | How the import, the export and the Excel file in OneDrive work; what is connected both ways, one way, and not at all |
| **4** | [Guideline](#part-4-guideline) | The owner's rules for every change, and how the project is built and moved |
| **5** | [Version log and backlog](#part-5-version-log-and-backlog) | The versions so far, everything put aside for later, and what the owner still has to do |

---

# Part 1. The web app

## 1.1 In short

- **What it is:** the school management app of Capy Course (Capy Language Course). It handles:
  - tutors, students and their courses, with course rates;
  - the weekly schedule and lessons, with attendance and lesson reports;
  - students paying before the lesson (a photo of the transfer), checked by the admin tutor;
  - tutors' pay, with the salary slip in two languages;
  - Finance: revenue, tutor fees, gross profit, operating expenses, net income, cash, receivables, bank balances;
  - WhatsApp messages: payment reminders, lesson reports, monthly reports, invitations;
  - free slots and each tutor's weekly load;
  - the monthly student report (A4, PDF);
  - Learning: a syllabus, materials and tasks per student course.
- **The same rules as the Excel:** prices, admin fees, tutor fees, salaries and every money figure are worked out with
  the rules of the owner's CapyCourse workbook (part 2.2; code `capy/money.py` `terms()`), and checked against the
  Excel's own results in the installed Excel (part 3.4).
- **Languages and currencies:**
  - every page in English or Indonesian; each person chooses;
  - amounts in rupiah or NT dollars, with the other currency small underneath, at the day's exchange rate (free
    ExchangeRate-API, shown at the bottom of every page).
- **Data:** the owner's real CapyCourse data is in the app's database on this PC, imported from the workbook (about
  18 tutors, 163 students, 217 courses, the 2026 tutors' pay: 2,635 rows and 74 salary payments). Tests and
  screenshots use made-up data only.
- **The same way of working on every screen** (guide part 6):
  1. fill in the form;
  2. **Preview**: before → after, changed rows marked;
  3. **Save** (or Edit / Cancel);
  4. the green message offers **Undo**.

  Only your own last change can be undone, and only if nobody changed the record since. If someone changed it while
  you looked at the preview, the app stops and asks you to look again. Nothing is deleted for good: removing hides,
  stopping keeps the history. Every change is in the change log (who, when, what).

## 1.2 Who uses it, and who sees what

| Role | Who | Sees and does |
|---|---|---|
| **Admin tutor** | the owner | everything: all people with prices, admin fees, contact, address and notes; all lessons; all payments with proofs and accounts; every tutor's pay and slip; Finance; Settings; Data; the Excel copy |
| **Tutor** | each tutor | their own students (subject, class type, **their own fee**, phone; no price, admin fee, e-mail, address, birth date or notes); their own lessons (also as a substitute); reporting; whether a lesson is paid; their own pay and slips (not the account it was paid from, nor the owner's notes); Learning for the courses they teach; their teaching hours |
| **Student** | each student; **the parents use the same student account** (owner's rule: no parent accounts, no parent fields) | their own page and lessons, answering coming / can't come, paying and their own proofs, their monthly reports, My learning (handing in tasks) |

- **Signing in** (guide part 1):
  1. The admin tutor gives the person their **sign-in code** (8 letters and numbers, on their page under "Sign-in";
     easiest with *Invite*).
  2. The first time, the person types only the code → *Sign in*.
  3. They choose a password (at least 8 characters) and type it twice.
  4. Next time: code (or, for tutors, e-mail) and password.
- **Safety:**
  - after 5 wrong passwords the account waits 15 minutes;
  - after 20 wrong sign-ins from one device, that device waits 15 minutes;
  - a page someone may not see says "Not for your account";
  - every form is protected against forged requests.
- **Sign out:** at the bottom of the side menu on a PC; at the top right on a phone.
- **The menu:** on a PC the side menu; on a phone a bottom bar with four items + **More** (the rest is listed on the
  Profile page). For a student: Home, My lessons, Pay, My learning, More (My monthly reports).

## 1.3 The functions, area by area

Each function: **what it does**, **how** (the clicks), **rules**, and **in the Excel** (where it goes; the full
picture of what is connected is in part 3.2). Excel letters are the original ones (see the note at the top and part
2.1a), except where a line says otherwise.

| Area | Functions |
|---|---|
| **A. People and courses** | A1 Home · A2 Students · A3 Several courses, switching tutor, substitutes · A4 Tutors · A5 Course rates and the tutor's fee |
| **B. Schedule and lessons** | B1 Weekly times and the Schedule · B2 Reporting a lesson · B3 Coming or not · B4 Free slots and weekly load |
| **C. Payments by students** | C1 Paying before the lesson · C2 Checking payment proofs · C3 E-mail for payment proofs · C4 Payment accounts |
| **D. Tutors' pay** | D1 Tutors' pay · D2 Bonus, correction, salary payment · D3 The salary slip · D4 My pay |
| **E. Finance** | E1 The Finance area · E2 Overview · E3 Revenue · E4 Receivables · E5 Expenses and net income · E6 Cash & accounts (bank balances) |
| **F. Messages, reports and learning** | F1 Payment reminders and the payment rule · F2 Sharing a lesson report · F3 Inviting · F4 Monthly student report · F5 Learning |
| **G. Settings, data and safety** | G1 Profile · G2 Settings and the change log · G3 Brand · G4 Salary slip layout · G5 Data page · G6 Practice data · G7 Backups · G8 Installing on the phone · G9 Daily self-check · G10 Help and What's new · G11 Import note, export note and the logs · G12 The Excel file in OneDrive |

### A. People and courses

#### A1. Home (guide part 2)

- **What it does:** the first page after signing in, different for each role; every tile opens its details.
  - **Admin tutor:** active students, students on break, active tutors, students without a tutor, each tutor's number
    of students, payment proofs waiting, lessons students can't come to, earlier months with salary still to pay,
    the number of overdue students, the payment accounts tile, and the red self-check card when something is wrong.
  - **Tutor:** lessons today, lessons to report, their students, this week's load ("6 of 30 hours"), tasks to score,
    their pay this month.
  - **Student:** their course and price per session, coming lessons to answer, *Pay now*, tasks to do, a red notice
    when a payment is overdue.
- **How:** *Home* in the menu.
- **Rules:** the numbers count by themselves; nothing is typed here.

#### A2. Students (guide part 3)

- **What it does:**
  - **The list:** every student (person) with their courses: subject · class type · tutor, an **NTD** badge when the
    course is paid in NT dollars, and a badge for a course on break or stopped; the **full name** under the nickname
    (0.15).
  - **Chips and search:** All / Active / On break / Stopped, and a search box (nickname, full name or tutor).
  - **Names and contact (0.15):** nickname, **full name**, **WhatsApp number**, **LINE ID** (Edit student); a course
    may have its own *Nickname with this tutor* (Edit course). **One full name = one student:** the same full name on
    two Excel rows is one child with two courses; the same nickname with two full names is two children.
  - **The tab Monthly reports** (A15).
  - **A student's page:** every course with its price per session (own price or course rate), admin fee, tutor's fee
    (worked out), **currency** (IDR / NTD, "the price and admin fee are in this currency"), status, start date, note,
    weekly times, and the buttons *Edit student*, *Edit course*, *Add course*, *Monthly report*, *Learning*,
    *Invite*.
- **How:**
  1. *Add student* (name, contact) → Preview → Save.
  2. The app then opens *Add course*: tutor, subject, class type, price, admin fee, currency (IDR / NTD), status →
     Preview → Save.
  3. To change: the student → *Edit student* (the person) or *Edit course* (tutor, prices, currency, status).
- **Rules:**
  - nothing is deleted: set a course to *Stopped*; a student whose courses are all stopped can't sign in;
  - empty subject = the tutor's course (when the tutor has one); empty price = the course rate; empty admin fee = the
    rule in A5;
  - the currency is the currency of the course's own price and admin fee (e.g. a group class in Taiwan pays in NTD).
- **In the Excel:** Setup P (nickname), **Q:S** (full name, WA number, LINE ID; the owner's columns since 0.15), then
  the course columns: original Q:W and AA (teacher … currency), in the owner's file now **T:Z and AD** (currency a
  dropdown); both ways (part 3.2). The lesson rows and RECORDS use the full name (part 2.3).

#### A3. Several courses, switching tutor, substitutes (guide part 14)

- **What it does:** one student (one sign-in) can have several courses, each with its own tutor (e.g. English with
  one tutor, Mandarin with another). A course can switch to another tutor for good, or one lesson can get a
  substitute.
- **How:**
  - another course: the student's page → *Add course*;
  - switch for good: *Edit course* → the new tutor → Preview → Save;
  - a substitute for one lesson: the lesson → *Move or cancel* → Tutor → the substitute → Preview → Save.
- **Rules:**
  - after a switch, the coming lessons nobody touched yet go to the new tutor;
  - a substitute sees and reports that lesson; it shows "Substitute for …";
  - the tutor's fee uses the substitute's own admin-fee-free setting;
  - a lesson changed by hand is never made again by the weekly time.
- **In the Excel:** a substitute's lesson goes into the substitute's area with "substitute for …" in its note and its
  price written in the row, in the course's currency (part 3.5).

#### A4. Tutors (guide part 4)

- **What it does:** the list of tutors with their courses, number of students, start date and whether they are
  active. Each tutor's page: bank details (account number as dots), sign-in code, students, teaching hours, *Invite*.
- **How:** *Tutors* → *Add tutor*, or a tutor → *Edit tutor*; tick the courses they teach.
- **Rules:**
  - tutors are never deleted: untick *Active*;
  - **Admin fee free** = no admin fee is kept from their lessons.
- **In the Excel:** Setup A:J (teachers) and AQ:AR (teacher courses); both ways.

#### A5. Course rates and the tutor's fee (guide part 5)

- **What it does:** the usual price and admin fee per subject and class type (e.g. English · Kids). The tutor's fee
  per session is worked out by itself: price − admin fee.
- **How:** *Course rates* → *Edit* on a row, or *Add course rate*.
- **Rules:**
  - **which admin fee counts:** the student's own (0 = none) → else 0 for an admin-fee-free tutor → else the course
    rate's → else the default admin fee (Settings);
  - **which price counts:** a price typed on the lesson → else the student's own → else the course rate;
  - course rates are always rupiah; a student paying in NTD has their own price and admin fee in NTD (times the rate).
- **In the Excel:** Setup AK:AN; both ways.

### B. Schedule and lessons

#### B1. Weekly times and the Schedule (guide part 11)

- **What it does:**
  - each student course has weekly times (e.g. every Monday and Thursday at 16:00, 60 minutes, GMT+7 or GMT+8);
  - the app makes the lessons from them, 4 weeks ahead;
  - *Schedule* shows the week: every day, every lesson and its state (planned, student comes, can't come, to report,
    present, absent, cancelled).
- **How:**
  - a weekly time: the student → *Add weekly time* → day, time, length, time zone → Preview → Save;
  - *Schedule*: ‹ › for the week before / after, the calendar button to jump to any month, or *This week*; the admin
    can pick one tutor;
  - one lesson: open it → *Move or cancel*; an extra lesson: *Add a lesson*.
- **Rules:**
  - times show in each person's own time zone (Profile);
  - a student on break or stopped gets no new lessons;
  - changing a weekly time changes only the coming lessons nobody touched yet; reported, answered or moved lessons
    stay as they are;
  - a moved lesson is never made again on its old day;
  - a weekly time outside the tutor's teaching hours, or over the healthy hours, gets a note in its preview (B4).
- **In the Excel:** not written (only lessons reported Present go into the Excel, B2).

#### B2. Reporting a lesson (guide part 12)

- **What it does:** after a lesson the tutor writes down:
  - attendance: present, absent or excused;
  - sessions: 1, or 2 for a 2-hour lesson, as in the Excel;
  - topic, notes (private, never shared) and homework;
  - **Unit taught** (optional): the unit of the student's syllabus the lesson covered; it then counts as done (F5).

  *To report* lists the lessons that took place without a report.
- **How:** *Home* or *Schedule* → the lesson → *Report this lesson* → fill in → Preview → Save.
- **Rules:**
  - a tutor reports only their own lessons; the admin tutor can report every lesson;
  - only lessons reported **Present** count for the bill and the tutor's pay;
  - the lesson page shows the tutor's pay for that lesson.
- **In the Excel:** a Present lesson goes into its tutor's area in CAPYCOURSE LESSONS (once, "App #…"); every
  reported lesson (also absent / excused) goes into CAPY LESSON REPORTS, without the notes.

#### B3. Coming or not (students, guide part 13)

- **What it does:** students see their coming lessons and answer *I'll be there* or *I can't come*. The tutor and the
  admin tutor see the answer; "can't come" lessons are listed on the admin tutor's Home.
- **How:** *Home* or *My lessons* → tap the answer under the lesson.
- **Rules:**
  - the answer can be changed until the lesson starts;
  - "I can't come" does not cancel the lesson by itself: the admin tutor moves or cancels it.
- **In the Excel:** not written (app only).

#### B4. Free slots and weekly load (guide part 35)

- **What it does:** for each tutor, when they are still free in a week and how many hours they teach, against a
  healthy number of hours per week, to place a new student with a tutor who has room.
- **How:**
  - teaching hours: *Tutors* → the tutor → *Teaching hours* → *Add teaching hours* → day, from, until, time zone →
    Preview → Save (a tutor adds their own in *Profile → Teaching hours*);
  - *Schedule → Free slots*: one card per tutor with the load ("24 of 30 hours", a bar: green, orange near the limit,
    red over it) and the free times per day; ‹ › or the calendar for another week; choose a subject to see only its
    tutors;
  - the healthy hours: *Settings → Edit school details → Healthy hours per week* (starts at 30).
- **Rules:**
  - free times = teaching hours minus that week's lessons, in pieces of at least 30 minutes;
  - "until" at or before "from" means past midnight (e.g. 22:00–01:00);
  - the load counts the week's lessons the tutor teaches, also as a substitute; cancelled lessons don't count;
  - nothing is blocked: a weekly time outside the hours, or over the healthy hours, only gets a note in its preview;
  - a tutor sees only their own card.
- **In the Excel:** Setup BB:BF (teaching hours) and AC26 (healthy hours); both ways (for each teacher in the Excel's
  list, the Excel's hours replace the app's).

### C. Payments by students

#### C1. Paying before the lesson (students, guide part 15)

- **What it does:** lessons are paid before they start. The student ticks the lessons, sees the amount and the
  accounts to pay into, and sends a photo of the transfer.
- **How:** *Pay* (or *Pay now* on Home) → tick the lessons → pay with the details shown → *Choose file* (a
  screenshot of the banking app is fine) → *Send payment proof*.
- **Rules:**
  - only lessons that haven't started can be paid here; owed lessons that already took place can be paid too
    (marked "already took place");
  - the lesson shows *Proof sent* until it is checked, then *Paid*; a rejected proof shows the reason and the lesson
    is *Not paid* again;
  - photos are made smaller before sending; at most 5 MB; JPG, PNG or PDF;
  - a 2-hour lesson counts as 2 sessions.
- **In the Excel:** the photo stays in the app; once accepted, the lesson's *paid into* and *Received ✓* go into the
  Excel with the lesson (when it is reported Present).

#### C2. Checking payment proofs (guide part 16)

- **What it does:** *Payments* lists the proofs to check, with the photo, the amount and the lessons; the admin's
  Home shows how many are waiting.
- **How:**
  1. *Payments* → look at the photo and the amount.
  2. Choose **Paid into** → *Accept payment*; or write a reason → *Reject*.
  3. Tapped the wrong one: *Undo* in the green message right away; later, on the *Accepted* or *Not accepted* tab:
     *Back to 'To check'*.
  4. A proof that came by WhatsApp: the lesson → *Mark as paid / not paid* → Preview → Save.
- **Rules:**
  - the app never picks an account for you;
  - **No show · not paid:** a lesson still not paid when it starts shows this to the student and the tutor, and counts
    0. When it starts is a setting (*Settings → Edit payment settings*: at the lesson's start, a number of hours
    before, or off); marking it paid removes it.
- **In the Excel:** see C1.

#### C3. E-mail for payment proofs (guide part 17)

- **What it does:** an e-mail for every new payment proof, sent free through the owner's own Gmail.
- **Rules:**
  - the Gmail app password stays only in `.env` on this PC (never uploaded);
  - the address is set in *Settings → Payment settings → E-mail for payment proofs* (starts as the owner's own);
  - the e-mail holds only the student's name and the amount;
  - without it the app still works.
- **In the Excel:** not written.

#### C4. Payment accounts (guide part 19)

- **What it does:** the accounts students pay into, each with name, bank, account number, holder, currency (IDR /
  NTD), *Show to students*, and a **starting balance with its date**. Students see the accounts marked *Show to
  students* on the Pay page; the admin chooses one as *Paid into* when accepting a payment.
- **How:**
  - *Settings* → *Payment accounts* (or the tile on Home) → *Add account*, or *Fill in* / *Edit* → Preview → Save;
  - *Remove* asks first, then takes the account out of the lists;
  - the starting balance: *Edit* → the balance the bank shows and its date (e.g. Rp 12,500,000 on 1 Dec 2026).
- **Rules:**
  - an account without bank and number is not shown to students;
  - a removed account stays in past payments and can be restored below the list (or undone right away);
  - account numbers show as dots (eye button);
  - the **current balance** = that starting balance + total deposits after the date − total withdrawals (E6).
    Without a starting balance the app counts from 0 on the start date, which is not the bank's balance, and
    Finance says so.
- **In the Excel:** Setup AV:AZ (accounts) and BH:BJ (starting balances); both ways.

### D. Tutors' pay

#### D1. Tutors' pay (guide part 21)

- **What it does:** each tutor's salary per month with the same rules as the Excel, what was paid and what is still
  to pay.
- **How:**
  - *Tutors' pay*: every tutor of the month with sessions, salary, paid, still to pay and a status (Not paid, Partly
    paid, Paid);
  - another month: ‹ › or the calendar (any month of any year); a red dot = salary still to pay, green = all paid,
    grey = before the start date; *This month* brings you back;
  - *Check and pay* (or tap a tutor): the month in steps:
    1. how the salary is made (lessons, bonuses, corrections);
    2. one line per student, as on the slip, with whether the students paid those lessons;
    3. every lesson and row that counts;
    4. the salary payments and, at the bottom, *Pay this salary* (D2).
- **Rules:**
  - only lessons reported Present count: sessions × (price − admin fee);
  - rows from the Excel (lessons, bonuses, corrections typed there) count with the Excel's own rules: blank sessions
    = 1, a bonus counts only its amount, a correction without a student counts its amount, a typed teacher's pay wins,
    an NTD student's lessons have NTD prices;
  - rows from the Excel are shown as they are; fix one with a Correction, as in the Excel;
  - months before the start date show their salary, but nothing counts as still to pay ("Still to pay (from the
    start month)" in the Excel); Home shows earlier months still to pay.
- **In the Excel:** the Excel works out the same salary itself (RECORDS); the import compares both per tutor per month.

#### D2. Bonus, correction, salary payment (guide part 22)

- **What it does:** the three things typed for a tutor's pay, like in the Excel:
  - a **bonus**: an amount;
  - a **correction**: + or − sessions of a student, or an amount, with the reason;
  - a **salary payment**: what was paid, when, from which account.
- **How:**
  - a bonus or correction: *Tutors' pay* → the tutor → *+ Bonus* or *+ Correction* → fill in → Preview → Save;
  - a salary payment:
    1. *Check and pay* → look at steps 1 to 3;
    2. *Pay this salary* shows a short checklist (sessions, students who have not paid yet, still to pay);
    3. *Salary payment of Rp …* → the form shows the month's summary again, tutor and month fixed, the amount filled
       in with what is still to pay (change it if you paid another amount);
    4. Preview → Save; Undo in the green message.
- **Rules:**
  - only the admin tutor adds these;
  - a salary payment only from a tutor's month after its review (no direct button on the list); the preview warns
    when it is more than still to pay;
  - a correction needs sessions or an amount, and a reason; sessions need a student (their fee per session counts);
  - only the ones made in the app can be edited here; the ones from the Excel are changed in the Excel.
- **In the Excel:** bonuses and corrections into the tutor's area in LESSONS, salary payments into RECORDS U:Z, each
  with its mark in *Entered by* ("App · … · pay #…" / "salary #…"); both ways.

#### D3. The salary slip (guide part 23)

- **What it does:** the same slip as in the Excel ("SLIP GAJI TUTOR"), in English or Indonesian, A4:
  - the title with the logo, the school, the slip number CC-year-month-TUTOR;
  - tutor, period, course, payment status ("Paid Rp … of Rp …" until the month is fully paid);
  - one line per student with sessions, fee per session and total; the bonuses;
  - total sessions, total income in Rp (and NTD);
  - the tutor's bank details, "Hormat kami", who signs it, the footer;
  - the grey table header, 25 table lines, the double line above the totals, Arial like the Excel.
- **How:** *Tutors' pay* → *Salary slip* (or the tutor's month → *Salary slip*) → *English* or *Bahasa Indonesia* →
  *Print / save as PDF* → *Save as PDF* (or a printer), A4.
- **Rules:**
  - the slip starts in your own language; the English slip uses the English footer (Settings);
  - the account number is dots on screen, in full on paper and in the PDF;
  - on a phone the empty table lines are left out; the printed slip fits one A4 page;
  - its parts, order, logo and colour follow the slip layout (G4).
- **In the Excel:** CAPYCOURSE SLIP: H3 tutor, H4 month, H7 language; laid out by the same slip layout.

#### D4. My pay (tutors, guide part 24)

- **What it does:** a tutor sees their own salary per month: sessions, salary, paid, still to pay, and their slips.
- **How:** sign in as the tutor → *My pay* (Home also shows *My pay this month*) → a month, or *Salary slip*.
- **Rules:** only their own; when and how much was paid, but not from which account, nor the owner's notes.

### E. Finance (admin tutor only, guide part 31)

#### E1. The Finance area

- **What it does:** the school's figures in one place, with the same rules as the Excel (CAPYCOURSE RECORDS).
- **How:**
  - *Finance* in the menu;
  - at the top: the tabs (Overview, Revenue, Receivables, Expenses, Cash & accounts), *Month | Year* and the period
    (‹ › or the calendar);
  - the period stays when you change tabs; every figure or line opens its details.
- **Rules:**
  - finance words, each with the RECORDS word it comes from (the word map: `docs/FINANCE_TERMS.md`);
  - practice data is included with a note until it is removed;
  - the import checks these figures against RECORDS rows 114–117.
- **In the Excel:** the sheet CAPY FINANCE, in the same order and words (part 2.3).

#### E2. Overview

- **What it does:**
  1. **First the bank balances:** the total current balance (all accounts, in rupiah) and one card per account with
     its current balance ("since <date>", or "No starting balance yet" with a note and a link).
  2. **Four key figures:** Revenue, Cash received, Outstanding (with the number of lessons), Net income.
  3. **The income statement:** Revenue − Tutor fees (of which bonuses) = Gross profit − Operating expenses = Net
     income; in *Year*, the 12 months side by side, each cell opening its month.
  4. **The operating figures:** sessions, active tutors, active students, salaries paid, salaries payable, prepaid,
     unpaid no-shows.
- **Rules:**
  - **Revenue** = the lessons that **took place** (reported Present, or a lesson row in the Excel): sessions × price,
    the Excel's "Students paid";
  - a lesson paid before it takes place is **prepaid** and becomes revenue in the month it takes place, so nothing is
    counted twice;
  - **Tutor fees** = the Excel's "Teachers' pay" (bonuses included); **Gross profit** = revenue − tutor fees,
    "CapyCourse keeps";
  - **Cash received** = payments accepted, and lessons with Received ✓ in the Excel;
  - **Outstanding** = lessons from the start date that are not paid.

#### E3. Revenue

- **What it does:** where revenue, tutor fees and gross profit come from: by kind (lessons, bonuses, corrections),
  then *By tutor*, *By subject*, *By student*, or *Transactions* (every row of the month with its price, the tutor's
  fee, and whether it comes from the app or the Excel).

#### E4. Receivables

- **What it does:** what each student still owes, by age (0–7, 8–30, over 30 days), for the period or *All open
  items*. *Send payment reminders* opens *Payments → Reminders* (F1), the one place to send them.

#### E5. Expenses and net income (guide part 34)

- **What it does:** what Capy Course spends (rent, internet, teaching materials …) and the net income: gross profit
  minus operating expenses.
- **How:**
  - *Finance → Expenses* → Month or Year and the period;
  - *Add expense* → date (today written in), category (tap one), what for, amount, paid from (an account; empty =
    cash), note → Preview → Save; *Edit* or *Remove* on a line; Undo;
  - the categories: *Settings → Expense categories* → *Add category*, *Edit* (the new name is used on its
    expenses), *Remove*. They start as Rent, Internet & phone, Teaching materials, Marketing, Transport, Bank fees,
    Other.
- **Rules:**
  - an amount paid from an NTD account is in NTD; the app counts it in rupiah with the day's rate (the Excel with
    Setup AC16);
  - net income is red when below 0;
  - Remove hides an expense; Undo brings it back.
- **In the Excel:** the typed sheet CAPY EXPENSES (blue columns typed, grey ones automatic: Amount IDR, Entered by;
  dropdowns for category and account), CAPY FINANCE part 2 (in the income statement) and part 6 (per category). A row
  typed in CAPY EXPENSES comes into the app on import, never twice.

#### E6. Cash & accounts (the bank balances)

- **What it does:**
  1. **First each account**, like the owner's BANK ACCOUNT sheet: **Starting balance** (with its date) + **Total
     deposits** (cash received into it; "of which … not in RECORDS yet" for paid lessons not taught yet) − **Total
     withdrawals** (salaries · operating expenses paid from it) = **Current balance** (in the account's currency, and
     in rupiah for an NTD account), and the **total current balance**.
  2. **The balance at the end of each month** of the period's year: one row per month, one column per account, in
     the account's currency ("so far" for the current month; — before the starting date and for months still to
     come).
  3. Cash received per account in the period, every payment received, and the prepaid lessons.
- **Rules:**
  - current balance = the starting balance from the bank on its date + total deposits − total withdrawals after that
    date;
  - **without a starting balance the app counts from 0 on the start date, which is not the bank's balance**; the
    account says so in red, with *Type the starting balance*;
  - cash (an expense without an account) is not taken from any account.
- **In the Excel:** CAPY FINANCE part 1 ACCOUNT BALANCES (the same columns, the total, the month-end table, as
  formulas).

### F. Messages, reports and learning

#### F1. Payment reminders and the payment rule (guide part 32)

- **What it does:** one list of today's payment reminders, one per student, ready to send with WhatsApp, and a rule
  for students who stay behind with paying.
- **How:**
  - *Payments → Reminders*: each card shows the student, their lessons, the amount and the kind (*3 days before*, *On
    the day* for a coming unpaid lesson; *3 / 7 / 14 days late* for a lesson that took place and is still owed);
  - *Send with WhatsApp* opens a ready, friendly message in the student's language (or *Copy* it) → *Mark as sent*:
    the card goes to *Sent reminders* (Undo);
  - *Owe, nothing due today*: students who still owe but have no reminder today; they can be reminded now;
  - the rule: *Settings → Edit payment settings* → *When lessons are still owed* (Keep teaching / Warn / Pause
    lessons) … *for more than* (3 / 7 / 14 / 30 days), and which reminders are on.
- **Rules:**
  - nothing is sent by itself; WhatsApp is free (a link, no message service); each lesson gets each reminder once;
  - **Warn:** the student sees a red notice on Home and Pay; the tutor sees "Payment overdue" on that student's
    lessons; the admin's Home shows how many students are overdue;
  - **Pause:** the same, and their coming lessons show "Paused · payment overdue" and are not taught; nothing is
    deleted; they come back by themselves when the owed lessons are paid.
- **In the Excel:** Setup AC23–AC25 (the rule and the reminders, in words; both ways) and CAPY FINANCE part 7
  (reminders sent and overdue students).

#### F2. Sharing a lesson report (guide part 33)

- **What it does:** sends a lesson's report to the student's WhatsApp (the phone on the student's page): date,
  subject, tutor, attendance, topic and homework.
- **How:** the reported lesson → *Share with student (WhatsApp)* → send.
- **Rules:**
  - the tutor of that lesson and the admin can share it; the notes stay private;
  - the lesson shows "Shared with student" with the time (it can be shared again).
- **In the Excel:** CAPY LESSON REPORTS, column "Shared with student".

#### F3. Inviting tutors and students (guide part 30)

- **What it does:** a ready message per tutor or student, in their language: the app's address, their sign-in code,
  how to choose a password and put the app on the home screen.
- **How:** the person → *Invite (WhatsApp message)* → the language → *Send with WhatsApp* (a chat with their phone)
  or *Copy the message*.
- **Rules:**
  - only the admin invites; free (no message service);
  - the address comes from *Settings → Brand → App address* (while only on this PC, the message says the address
    follows);
  - a number written 0812… becomes +62 812… for WhatsApp.

#### F4. Monthly student report (guide part 36)

- **What it does:** one A4 page per student and month, with the brand (logo and colour as on the slip), in English or
  Indonesian:
  - the courses;
  - attendance (present / absent / excused, sessions taught);
  - every reported lesson (date, subject, tutor, attendance, topic with the unit, homework);
  - the units covered that month and each course's syllabus progress;
  - the month's tasks with their scores and the average;
  - the month's payments (revenue, paid, outstanding).
- **How:**
  - one student: their page → *Monthly report* → the month (‹ › or the calendar), the language, *Show payments* off
    if wanted → *Print / save as PDF*, A4;
  - *Share (WhatsApp)*: a short message in the student's language (the month's attendance, where to open the
    report); the month is marked "shared on" (Undo);
  - the whole month: *Students → Monthly reports*: every student with lessons that month, *Open* and *Share*; *Not
    shared yet* shows who is left.
- **Rules:**
  - only reported lessons count (cancelled ones don't); notes stay private;
  - payments use the Finance words and rules;
  - a tutor sees their own students and only the lessons they taught, without payments;
  - a student sees their own under *My monthly reports*.
- **In the Excel:** CAPY LESSON REPORTS part "PER STUDENT PER MONTH" (formulas on the lesson rows, and when it was
  shared).

#### F5. Learning: syllabus, materials, tasks (guide part 37)

- **What it does:** every student course has its own Learning page (the student's page → *Learning*) with three
  tabs:
  - **Syllabus:** the student's own list of units in order (e.g. 1 Greetings, 2 Colours, 3 Numbers), with "4 of 12
    units done" as a bar and the dates each unit was taught;
  - **Materials:** links to worksheets, books, videos, websites (Google Drive, YouTube …), optionally per unit;
  - **Tasks:** given by the tutor, handed in by the student, scored 0–100 with a comment.
- **How:**
  - *Add unit* → the title → Preview → Save; ↑ ↓ change the order; *Edit*, *Remove* (Undo);
  - *Copy from another student* → their course → *Copy*: their units and materials are added at the end; afterwards
    the two lists are separate;
  - a unit becomes **done** when a lesson is reported with it under *Unit taught* (B2): the only way;
  - *Add material* → a title and the link (https://), optionally the unit;
  - *Give a task* → title, what to do, due date, link (optional);
  - the student: *My learning* → the course → *Hand in* → *Handed in* on, a note, a link to their work (e.g. a photo
    in Google Drive);
  - scoring: Home → *Tasks to score* → *Give a score* → 0–100 and a comment → Preview → Save.
- **Rules:**
  - materials and work are **links only**: nothing is stored in the app;
  - a task is To do, Late (due date passed, not handed in), Handed in or Scored;
  - a score is a whole number 0–100; the course shows the average;
  - after scoring the student can't change what they handed in;
  - a tutor changes only the courses they teach; a student only sees their own and hands tasks in.
- **In the Excel:** CAPY LESSON REPORTS: a Unit column in the lesson rows, SYLLABUS UNITS ("Taught this year" a
  formula on the lesson rows), SYLLABUS PROGRESS (units done, in total, done %: formulas), TASKS AND SCORES (the
  course average as a formula). One way: change them in the app.

### G. Settings, data and safety

#### G1. Profile (guide part 9)

- **What it does:** each person's own choices:
  - English or Indonesian;
  - rupiah or NT dollars;
  - Indonesia time (GMT+7) or Taiwan time (GMT+8);
  - light, dark or automatic screen;
  - the password.

  Tutors also keep their teaching hours here. It shows how to install the app on the phone and, on a phone, the More
  list of the other pages.
- **How:** *Profile* (on a phone: *More*) → choose → *Save choices*.
- **Rules:** every amount shows in your currency with the other currency small underneath, at the day's rate; in
  amount fields the other currency shows while you type.
- **In the Excel:** not written (app only).

#### G2. Settings and the change log (guide part 10)

- **What it does:**
  - **Brand** (G3) and **Salary slip layout** (G4);
  - **School details:** default admin fee, start date, the slip footer in Indonesian and English, who signs, healthy
    hours per week;
  - **Payment settings:** the e-mail for payment proofs, the "No show · not paid" moment, the payment rule and the
    reminders;
  - **Payment accounts** (C4) and **Expense categories** (E5);
  - **Self-check** (G9);
  - below them, the **change log**: when, who, what.
- **How:** *Settings* → *Edit school details* (or *Edit payment settings*) → Preview → Save.
- **Rules:**
  - the default admin fee is used only when neither the student nor the course rate has one;
  - every setting is written in its box: nothing is filled in secretly;
  - private details (the e-mail, account numbers) show as dots (eye button).
- **In the Excel:** Setup AC6–AC10 and AC18–AC26; both ways.

#### G3. Brand: logo, names, colour (guide part 26)

- **What it does:** the school's identity in the app and on the slip:
  - the logo;
  - the school name (on the slip; Excel Setup AC8);
  - the app name (every page, the sign-in page, the browser tab);
  - a tagline and a contact line;
  - the main colour of buttons, links and chips;
  - the app address used in invitations (once online).
- **How:** *Settings → Brand → Change logo* → *Choose file* → *Save logo* (*Remove logo* asks first); names,
  tagline, contact, colour: *Edit brand* → Preview → Save.
- **Rules:**
  - a logo is JPG, PNG or WEBP, at most 5 MB; the app checks it is a real picture, turns it upright, removes hidden
    photo data and makes it 512 px; see-through parts stay;
  - old logos are kept, so Undo brings the one before back;
  - every colour is checked for easy reading in light and dark;
  - the first import takes the logo from the Excel slip while the app has none.
- **In the Excel:** the logo, colour, tagline (AC21) and contact line (AC22) go onto the copy's slip.

#### G4. Salary slip layout (guide part 27)

- **What it does:** how the slip is built:
  - the order of its parts (top, tutor and period, course and payment status, classes and totals, bank account,
    signature, footer) and which show;
  - which brand parts are at the top (school name, tagline, contact line, course summary, slip number);
  - the logo's place (right like the Excel, left, or none) and size;
  - the brand colour on or off;
  - the title in both languages.
- **How:** *Settings → Change the slip layout* (or the button on any slip) → drag a part by ⠿ or use ↑ ↓, the switch
  shows or hides it; the sample slip (a made-up tutor) changes at once → Preview → *Save* (Undo).
- **Rules:** the top and the classes always show; every slip (screen, print, PDF) uses the layout.
- **In the Excel:** the copy's CAPYCOURSE SLIP follows it: the same order, hidden parts moved below the printed area
  (hidden, not deleted), the logo in its place and size, the colour on the title and table, the titles from Setup
  AC19 / AC20; H3, H4 and H7 stay where they are.

#### G5. Data page: import, the updated Excel, the logs, backups

- **What it does:** the one place for data (admin only):
  - *Import* from the CapyCourse Excel, with the **import note** in its preview (G11);
  - **Download updated Excel**: the only Excel download in the app (with the switch *Include the practice data*);
  - the **Export log** and the **Import log** (G11);
  - *Download backup* / *Restore*;
  - add or remove practice data;
  - **Excel file in OneDrive** (0.17): the one file in the shared OneDrive folder, kept up to date by itself
    (G12).
- **How and rules:** part 3.1 (import and export), G6 (practice data), G7 (backups), G11 (notes and logs), G12
  (the Excel file in OneDrive).

#### G6. Practice data (guide part 20)

- **What it does:** made-up tutors and students to try every part of the app without touching real people, all with
  a *Practice* badge:
  - lessons with reports (topic, homework, notes);
  - payment proofs in every state;
  - a bonus, a correction, a salary payment;
  - expenses and teaching hours;
  - a shared monthly report;
  - a syllabus (one copied from the other) with materials, and tasks in every state.
- **How:** try them as yourself, or sign in as a practice student or tutor (two practice sign-ins with the password
  practice123). When done: *Data → Remove practice data* → check the numbers → *Remove practice data*.
- **Rules:**
  - removing deletes exactly the practice people with everything that belongs to them (lessons, proofs and their
    files, expenses, teaching hours, learning), after a safety copy;
  - never in the real Excel copy: only in the practice copy (part 3.6).

#### G7. Backups and safety copies (guide part 8)

- **What it does:** *Download backup* saves all the app's data in one file; *Restore* puts a backup back. A safety
  copy (checkpoint) is made by itself before every import, restore and practice-data change.
- **How:** *Data → Download backup*; to go back: *Restore from a backup file*, or *Go back to this copy* next to a
  safety copy → check the before / after numbers → *Restore now*.
- **Rules:** a restore replaces everything with the copy (a new safety copy is made first, so it can be reversed);
  afterwards you sign in again with the password that was valid in the copy.

#### G8. Installing on the phone (guide part 28)

- **What it does:** the app sits on the phone's home screen with the logo and opens like an app; without internet it
  shows "You are offline" instead of an error.
- **How:**
  - Android (Chrome): menu ⋮ → *Install app*;
  - iPhone (Safari): Share → *Add to Home Screen*;
  - PC (Chrome / Edge): the install icon in the address bar;
  - *Profile → Install on your phone* shows the same.
- **Rules:** works once the app is online (https); nothing private is kept on the phone; name and icon follow the
  brand.

#### G9. The daily self-check (guide part 29)

- **What it does:** once a day the app checks itself:
  - does the database answer?
  - is today's exchange rate there?
  - are the lessons made a week ahead?
  - are the free limits (database, photos) below 80 %?

  Something wrong: a red card on the admin's Home and an e-mail.
- **How:** nothing to do: it runs by itself (online at 06:00 Indonesia time; on this PC the first time Home is opened
  that day); *Settings → Self-check → Check now* to check at once.
- **Rules:** each problem is e-mailed once (again only when it comes back); the e-mail needs the Gmail app password
  (C3).

#### G10. Help and What's new

- **What it does:**
  - the **user guide** inside the app: 38 parts, each in the same order (what it does, how, rules, example), in
    English and Indonesian, with its version and date;
  - **What's new**: the version log, newest first.

  The version shows at the bottom of every page.

#### G11. Import note, export note, import log and export log (0.14)

- **What it does:**
  - **Import note:** the import preview lists, item by item, what the import changes in the app:
    - *New* (e.g. a student added in the Excel);
    - *Changed*, with before → after (e.g. Price per session 60,000 → 65,000);
    - *Removed*: only lesson rows and salary payments deleted in the Excel. Tutors, students and courses are never
      removed by an import.

    Parts compared: tutors, students and courses (also the currency), course rates, settings, payment accounts with
    starting balances, teaching hours, the Excel's lesson rows, salary payments and new expenses.
  - **Import log** (*Data → Import log*): every import, newest first: when, who, the workbook as imported (each
    import is kept as its own file), the number of changes; open one to read its note.
  - **Export note:** each updated copy is compared with the previous export: the same parts, plus the app's own
    lessons, bonuses, corrections, salary payments, expenses, bank balances and counts (lesson reports, syllabus
    units, tasks, monthly reports shared). It is written into the copy's sheet **WORKFLOW_CHANGE NOTE** (part 2.3),
    and kept in the export log.
  - **Export log** (*Data → Export log*): every updated copy, newest first: number, when, made by (the Data page or
    `update_excel.bat`), real or practice copy, size, changes; open one to read its note.
- **How:**
  - read a note: the number of changes in the log (or the note opens by itself after *Import now*);
  - *Download* a kept file;
  - *Delete* a file you don't need: a confirm page shows the file and its changes → *Delete this file*.
- **Rules:**
  - every file is kept until the owner deletes it; one at a time, after the confirm page; a deleted file cannot be
    brought back (download it first if it may be needed);
  - deleting the newest imported workbook is warned about: it is the base of the next updated copy, and the previous
    one is used instead;
  - files made before the logs existed are listed too ("made before the log"), so they can be deleted the same way;
  - the logs are not in backups or safety copies: they describe the files on this PC;
  - each deletion is in the change log.
- **In the Excel:** the export note in WORKFLOW_CHANGE NOTE (*CATATAN PERUBAHAN (CHANGE NOTE)*, at most 400 lines;
  the whole note is in the app).

#### G12. The Excel file in OneDrive, kept up to date by itself (0.17, guide part 38)

- **What it does:** the app keeps **one Excel file** in the owner's shared OneDrive folder up to date by itself:
  *Capy Course Management Excel.xlsx*. After a change in the app, the same update as the downloaded copy (part 3.1) is
  written into that same file. Same file and link: everyone the folder is shared with sees the newest data; OneDrive
  keeps every older version.
- **How (once):**
  1. *Data → Excel file in OneDrive → Sign in with Microsoft*: a short code, typed on microsoft.com/link → *Accept*;
  2. *Open folder* (the folder link is filled in) → *Use this file*;
  3. *Import from OneDrive* → the usual preview → *Import now*. Then the updates start.
- **When** (typed by the owner): *Update the file every* N minutes / hours / days (only when something changed in the
  app) and *Check for Excel edits every* N minutes / hours / days, each with a switch; *Update now*, *Check now*.
- **Rules:**
  - each update: the file's details → **paused** if someone saved it since the version the app knows → download →
    the update on that copy and its check (nothing written if it fails) → upload only if nobody saved it meanwhile
    (If-Match);
  - edits typed in the Excel (the owner, someone with the link, Excel online, the phone) are never written over: the
    updates pause, a red card on Home and the Data page, *Import from OneDrive* (preview, note, safety copy, log),
    then the updates go on;
  - no preview before an automatic update (the owner's exception, decision log), safety instead;
  - *Undo last update* (backups in `excel/onedrive/backups/`, the newest 20), only while the file is still what the
    app wrote; each update in the Export log (*OneDrive*) with its change note, and in the change log;
  - practice data never goes in;
  - the sign-in, the folder link and the file are private settings (`onedrive_*`): on this PC only, never in backups;
  - the timer runs while the app runs on this PC (`start.bat`); when the PC is off the changes wait;
  - this is the only owner workbook the app writes; the Financial Plan Automation files stay untouched.
- **Built:** `capy/onedrive.py` (code sign-in with the same public app and permission as Financial Plan Automation,
  `Files.ReadWrite offline_access`; Graph calls through urllib, no new library; free) and `capy/onedrive_sync.py`
  (timer in `app.py`, update, check, import, undo); `excel_export.export()` + `verify()` unchanged. Tests with a fake
  OneDrive (`tests/test_onedrive.py`). Replaces the first 0.17 (the file through the OneDrive folder on this PC, after a
  preview), which the owner did not want.
- **In the Excel:** the same sheets and cells as the downloaded copy (part 2.3).

---

# Part 2. The Excel file

## 2.1 The owner's workbook: the sheets as they were

The owner's CapyCourse workbook (in OneDrive). The app received a downloaded copy of it and keeps it in
`excel/source/`.

| Sheet | What it holds | Typed by the owner | Worked out by the Excel |
|---|---|---|---|
| **CAPYCOURSE SETUP** | The master lists and settings | **Teachers** A:J (rows 6–55): short name, slip name, active, admin fee free, bank, account number, holder, started on, note. **Teacher courses** AQ:AR. **Students** P:W (rows 6–505): student, teacher, class type, price per session (S), admin fee (T), active, subject, note. **Course rates** AK:AN. **Settings** AC6 default admin fee, AC7 start date, AC8 school name, AC9 slip footer, AC10 signed by, AC17 the NTD account | C teacher's courses, X teacher's fee (S − T), Y sessions this year, Z students' payments this year, AO rate's teacher fee, AC11 year (from YEAR), AC12–AC15 rows used, **AC16 the NTD rate** (from BANK ACCOUNT), AF the Capycourse accounts |
| **Since 29 Nov 2026 (the owner's change)** | Three columns inserted after Setup P: **Q Full name, R WA Number, S LINE ID**. Every Setup column right of P is now three places further right (teacher T, price V, admin fee W, currency AD, settings AF6–AF26 …). The letters in this table are the old ones; the app finds the columns by their header in row 5 | Q:S | — |
| **Since 30 Nov 2026 (the owner's request)** | RECORDS' SALARY PAYMENTS: **Z Slip number (automatic)** after Y Paid from; Note → AA, Month / Salary / Paid for / Still to pay (automatic) → AB:AE, Entered by → AF; the summary stays at AG | — | Z (like SLIP B5: CC-year-month-TEACHER) |
| **CAPYCOURSE LESSONS** | One area per teacher, 30 areas side by side | Row 1 the teacher; per row: date, student, kind (Lesson / Bonus / Correction), sessions (blank = 1), price (blank = usual), teacher's pay (only when different), paid into, note, Received ✓, Received on | rows used, teacher's pay, check (red when wrong), Entered by |
| **CAPYCOURSE RECORDS** | Everything worked out | **Salary payments** U:Z: teacher, month, paid on, amount, paid from, note (since 30 Nov 2026: U:Y and the note in AA; see 2.1a) | Rows A:T: every lesson of every area stacked (month, subject, sessions used, price used **M**, admin fee **N**, student paid **O**, teacher's pay **P**, CapyCourse keeps **Q**, received **T**); the summary per month (rows 114–122); money per account (rows 124–130); the teachers' salary per month (AG:AS); the history |
| **CAPYCOURSE SLIP** | The salary slip | H3 the teacher, H4 the month | everything else |
| **WORKFLOW** | The owner's explanation, in Indonesian: PENJELASAN SHEET A–E (the four CapyCourse sheets) and ALUR KERJA 1–4 | the owner's text | — |
| **HOW TO START, YEAR, CURRENCY, BANK ACCOUNT** | Sheets from the owner's **Financial Management** file (year, currency, all bank accounts with starting balance, deposits, withdrawals, current balance, month-end table) | — | BANK ACCOUNT's balance formulas show **#REF!** in this file, because its month sheets are not here |

## 2.1a Column letters: original (used in this file and in the code) and in the owner's file now

The app finds the columns by their header in row 5 (`capy/setup_layout.py`), so both layouts work. Everything right
of Setup P moved three places on 29 Nov 2026; RECORDS' salary payments changed on 30 Nov 2026.

| What | Original letters | In the owner's file now |
|---|---|---|
| Setup: teachers, teacher's courses | A:J, C | A:J, C (unchanged) |
| Setup: student (nickname) | P | P (unchanged) |
| Setup: full name, WA number, LINE ID | — | **Q, R, S** (new) |
| Setup: teacher, class type, price, admin fee, active, subject, note | Q, R, S, T, U, V, W | T, U, V, W, X, Y, Z |
| Setup: teacher's fee, sessions, payments this year (automatic) | X, Y, Z | AA, AB, AC |
| Setup: currency of the student course (dropdown) | AA | **AD** |
| Setup: settings | AC6–AC26 (AC16 the NTD rate, AC17 the NTD account) | AF6–AF26 (AF16, AF17) |
| Setup: the Capycourse accounts | AF | AI |
| Setup: course rates | AK:AN (AO automatic) | AN:AQ (AR) |
| Setup: teacher courses | AQ:AR | AT:AU |
| Setup: payment accounts | AV:AZ | AY:BC |
| Setup: teaching hours | BB:BF | BE:BI |
| Setup: starting balances | BH:BJ | BK:BM |
| RECORDS salary payments: teacher, month, paid on, amount, paid from | U, V, W, X, Y | U, V, W, X, Y (unchanged) |
| RECORDS salary payments: slip number (automatic) | — | **Z** (new) |
| RECORDS salary payments: note | Z | AA |
| RECORDS salary payments: automatic columns, entered by | AA:AD, AE | AB:AE, AF |
| RECORDS summary per teacher and month | AG:AS | AG:AS (unchanged) |

## 2.2 The rules the Excel uses (and the app copies)

Original letters; the owner's file now in brackets.

1. **Price per session:** a price typed on the lesson wins; else the student's own price (S [V]); else the course rate.
2. **Admin fee:** the student's own (T [W], 0 = none) wins; else 0 for an admin-fee-free teacher; else the course
   rate's; else the default (AC6 [AF6]).
3. **Teacher's pay** = sessions × (price − admin fee). A Bonus is its amount; a Correction fixes a mistake.
4. **NTD:** since 0.13 a student whose **currency (Setup AA [AD]) is NTD** has prices in NTD, counted in rupiah at the
   rate (AC16 [AF16]). Only when the currency is empty does the old rule apply: a lesson paid into the NTD account
   (AC17 [AF17]).
5. Only **received** lessons (✓) move the bank balances; only records from the **start date** (AC7 [AF7]) count.

## 2.3 What the app adds to the updated copy

The **updated copy** (`excel/exports/capycourse_export_<date>.xlsx`) is the owner's workbook plus the app's data.
Nothing is removed from the owner's sheets; only typed cells are filled, and the app's own sheets are added. Since
0.17 the same update is also written by itself into the one Excel file in OneDrive (G12). Setup letters below are the original ones; part
2.1a gives the owner's file's letters (e.g. the currency in AA is AD there).

| Where | What the app adds | Since |
|---|---|---|
| Setup A:J, AQ:AR, P:W, AK:AN | the app's tutors, tutor courses, students and courses, course rates (new ones in free rows) | 0.4 |
| **Setup AA "Currency of S and T (IDR / NTD)"** | each student course's currency, **with a dropdown** IDR / NTD | **0.13** |
| **Setup Q:S** (the owner's columns) | each student's full name, WhatsApp number and LINE ID from the app (an empty app value leaves the cell as it is) | **0.15** |
| **LESSONS student cells, RECORDS, SLIP, Setup SUMIFS, the student dropdowns** | the **full name** instead of the nickname: old lesson rows converted in the copy; "Full name (nickname)" when one full name has two courses with the same teacher; the formulas look students up by that written name (the same rule as `capy/student_names.py`). Only when Setup has the Full name column | **0.15** |
| Setup AC18–AC26 | AC18 English slip footer, AC19 / AC20 slip titles, AC21 tagline, AC22 contact line, AC23–AC25 the payment rule and reminders, AC26 healthy hours per week | 0.6–0.10 |
| Setup U6:U505 dropdown | "Break" added to Yes / No | 0.4 |
| Setup AV:AZ | payment accounts (account, bank, number, holder, currency) | 0.8 |
| Setup BB:BF | teaching hours (teacher, day, from, until, time zone) | 0.10 |
| Setup BH:BJ | each account's starting balance and its date | 0.10 |
| LESSONS (each tutor's area) | every lesson reported Present (with paid into and Received ✓), bonuses and corrections from the app; each marked "App #…" so it is never written twice | 0.4–0.6 |
| RECORDS U:Z | salary payments made in the app | 0.6 |
| RECORDS M6, N6 and SLIP B15 | the NTD rule changed to follow the student's currency (Setup AA) | **0.13** |
| CAPYCOURSE SLIP | the language choice (H7, Bahasa Indonesia / English) and the slip layout (order; hidden parts moved below the print area, never deleted; logo; colour; titles) | 0.5–0.6 |
| **CAPY FINANCE** (new sheet) | 1 ACCOUNT BALANCES (starting balance, total deposits, total withdrawals, current balance, the total, balance at the end of each month) · 2 INCOME STATEMENT PER MONTH (+ operating figures) · 3 REVENUE BY SUBJECT · 4 REVENUE BY STUDENT · 5 RECEIVABLES · 6 OPERATING EXPENSES BY CATEGORY · 7 FROM THE APP (prepaid, no-shows, reminders, the payment rule) | 0.8, part 1 first since **0.13** |
| **CAPY EXPENSES** (new typed sheet) | every operating expense of the year, with dropdowns for category and account | 0.10 |
| **CAPY LESSON REPORTS** (new sheet) | every reported lesson (date, teacher, student, subject, attendance, sessions, topic, homework, shared, **unit**; no private notes), PER STUDENT PER MONTH, SYLLABUS UNITS, SYLLABUS PROGRESS, TASKS AND SCORES | 0.9–0.12 |
| **WORKFLOW → WORKFLOW_CHANGE NOTE** | renamed in the copy (0.14). Below the owner's lines (kept word for word): explanations F–K of the newer sheets and blocks, steps 5–9 with the app, in Indonesian (0.13), and **CATATAN PERUBAHAN (CHANGE NOTE)**: what changed since the previous export, one line per change (0.14). The app's lines are marked in the hidden column D | **0.13–0.14** |
| HOW TO START, YEAR, CURRENCY, BANK ACCOUNT | **nothing**: left exactly as they are | — |

## 2.4 Values or formulas

- **Formulas, so the copy stays right when the owner types in Excel:** everything in CAPY FINANCE (on RECORDS and CAPY
  EXPENSES), Amount IDR in CAPY EXPENSES, the counts in CAPY LESSON REPORTS (per month, syllabus, tasks), and the
  owner's own RECORDS / SLIP formulas.
- **Values from the app (marked "(app)" where shown):** what the Excel cannot know: lessons paid but not taught yet,
  unpaid no-shows, the receivables list on that day, reminders sent, units taught in other years.
- **Starting values:** every formula carries the app's number as its first value; Excel recalculates when the copy is
  opened.

---

# Part 3. How the web app and the Excel work together

## 3.1 The flow in one picture

```
 Owner's workbook (OneDrive)          Capy Course Manager (this PC)              Updated copy
 ───────────────────────────          ─────────────────────────────              ────────────
 File → Save as → Download a copy ──► Data → Import (preview → Import now) 
                                       the app's database = the working data
                                       Data → Download updated Excel  ─────────► excel/exports/…xlsx
                                       (or update_excel.bat)                       checked: CHECK OK
                                       by itself every N min (0.17) ───────────► Capy Course Management Excel.xlsx
                                       (or Update now; Undo)                       in OneDrive, same file, CHECK OK
 The owner opens the copy, works in it, and may import that copy again ◄──────────┘
```

- **Import (Excel → app):** reads only the **typed** (blue) columns of the downloaded workbook, never the automatic
  ones, and never changes the file.
  - A safety copy is made first; the preview shows new / update / no change.
  - Tutors are matched by name, students by name + tutor; tutors and students are never deleted.
  - The pay rows of the workbook's year follow the Excel exactly: a row deleted in the Excel goes from the app too.
    Older years are never touched, and rows the app itself wrote ("App #…") are skipped, so they are never read twice.
  - The preview compares the app's salary per tutor per month with the Excel's own summary.
  - **The import note** lists every difference, item by item, before anything is saved; after *Import now* it is
    kept in the **import log** with the workbook as imported (G11).
- **Export (app → Excel):** builds the **updated copy** from the last imported workbook.
  - **The export note** (what changed since the previous export) goes into the copy's sheet WORKFLOW_CHANGE NOTE;
    every copy is kept in the **export log** until the owner deletes it (G11).
  - It writes only typed cells and the app's sheets; the owner's dropdowns, formulas and other sheets stay.
  - Only rows of the workbook's year are written.
  - It runs **only when asked**: Data → Download updated Excel (admin only), or `update_excel.bat` on the PC.
- **The Excel file in OneDrive (0.17, G12):** the same update, made by itself (every N minutes / hours / days, or
  *Update now*) on a downloaded copy of *Capy Course Management Excel.xlsx*, checked, and uploaded into that same
  file only if nobody saved it meanwhile. Edits typed in the Excel pause it until imported (*Import from OneDrive*).
  Never practice data; Undo from a backup.
- **Only that one workbook is written.** The Financial Plan Automation workbooks are never touched; merging into the
  Financial Management file is not built and belongs to Financial Plan Automation (backlog B5, B6).
- **One file, one place:** the updated copy (downloaded) and the OneDrive file (updated by itself) are the only Excel
  output of the app, both on the Data page; there is no other Excel / CSV download anywhere.

## 3.2 What is connected, item by item

Excel letters: original, then the owner's file now in brackets (part 2.1a).

| Item | Typed in the app | Typed in the Excel | App → Excel copy | Excel → app (import) |
|---|---|---|---|---|
| Tutors (name, slip name, active, admin fee free, bank, number, holder, started on, note) | ✓ | Setup A:J | ✓ | ✓ |
| Tutor courses | ✓ | Setup AQ:AR [AT:AU] | ✓ | ✓ |
| Students and courses (teacher, class type, price, admin fee, active, subject, note) | ✓ | Setup P and Q:W [P and T:Z] | ✓ | ✓ (one full name = one student; joins and splits shown in the import note) |
| **A student's full name, WhatsApp number, LINE ID** (0.15) | ✓ (Edit student) | **[Setup Q, R, S]** (new columns) | ✓ | ✓ (an empty cell keeps the app's value) |
| **How a lesson names its student** (0.15) | — (worked out: the full name, "Full name (nickname)" for two courses with one teacher) | LESSONS student cells | ✓ (old rows converted) | ✓ (matched by that written name) |
| **A course's currency (IDR / NTD)** | ✓ (the course) | **Setup AA [AD]** (dropdown) | ✓ | ✓ (empty = guessed from the lessons paid into NTD) |
| Course rates | ✓ | Setup AK:AN [AN:AQ] | ✓ | ✓ |
| School settings (default admin fee, start date, school name, slip footers, signed by, titles, tagline, contact, payment rule, reminders, healthy hours) | ✓ | Setup AC6–AC10, AC18–AC26 [AF…] | ✓ | ✓ |
| Payment accounts | ✓ | Setup AV:AZ [AY:BC] (names also from AF [AI]) | ✓ | ✓ |
| Starting balances (with date) | ✓ | Setup BH:BJ [BK:BM] | ✓ | ✓ |
| Teaching hours | ✓ | Setup BB:BF [BE:BI] | ✓ | ✓ (that teacher's Excel hours replace the app's) |
| Lessons reported Present | ✓ (reports) | LESSONS (tutor areas) | ✓ ("App #…") | the owner's own rows ✓; the app's rows are skipped |
| Bonuses and corrections | ✓ | LESSONS (kind Bonus / Correction) | ✓ | the owner's own rows ✓ |
| Received ✓ / paid into | ✓ (accepting a proof) | LESSONS | ✓ (the app never clears a ✓ typed in Excel) | ✓ (counts as cash received) |
| Salary payments | ✓ | RECORDS U:Y and note Z [AA] (slip number [Z] automatic) | ✓ | ✓ |
| The Excel file in OneDrive (0.17) | ✓ (by itself, or Update now) | the same workbook (also by others with the link) | ✓ written by itself, after its check, only if nobody saved it meanwhile | ✓ Import from OneDrive (edits pause the updates until imported) |
| Operating expenses | ✓ | CAPY EXPENSES | ✓ | ✓ (rows typed in Excel; never twice) |
| Lesson reports (topic, homework, unit), monthly reports shared, syllabus, tasks and scores | ✓ | — | ✓ (CAPY LESSON REPORTS) | ✗ (one way: change them in the app) |
| Finance figures, bank balances | worked out | worked out by formulas | ✓ (CAPY FINANCE) | ✗ (worked out on both sides with the same rules) |
| Slip language and slip layout | ✓ | H7 (language) | ✓ | ✗ (H3 / H4 / H7 stay the owner's) |
| Brand logo | ✓ | — | ✓ (on the slip) | first import only: taken from the Excel slip while the app has none |

## 3.3 What is not connected

- **Only in the app**, never in the Excel:
  - sign-in codes and passwords;
  - students' contact details (phone, e-mail, address, birth date, level);
  - weekly times, and lessons not yet taught or not Present;
  - students' answers (coming / can't come);
  - payment proof photos;
  - private tutor notes;
  - materials links and handed-in work links;
  - each person's profile choices;
  - the change log, backups and the e-mail settings;
  - the OneDrive sign-in, folder link and file (private settings) and the update backups (0.17);
  - the import log and the export log with their notes (the Excel copy carries only its own export note).
- **Only in the Excel**, never read by the app:
  - the automatic columns and summaries (RECORDS rows, rows 114–130, history; Setup X:Z);
  - the Financial Management sheets (HOW TO START, YEAR, CURRENCY, BANK ACCOUNT);
  - the admin fee per account (RECORDS row 136).
- **The exchange rate is kept on each side:** the app uses the day's rate from ExchangeRate-API; the Excel uses its
  own rate in Setup AC16 (from BANK ACCOUNT). When they differ, NTD amounts in rupiah differ slightly; the checks
  compare with the same rate.

## 3.4 How a copy is checked

- **Before it is handed out** (`excel_export.verify`, also in `update_excel.bat`), the check confirms:
  - only the allowed parts of the file changed, and every changed part is readable;
  - the owner's dropdowns and Setup formulas are all still there (plus exactly one new dropdown, Setup AA);
  - no shared formula lost its source;
  - every typed value equals the app;
  - each app sheet is complete (every lesson report, unit, task, expense, student-month);
  - every NTD rule follows the student's currency;
  - the WORKFLOW sheet has the owner's rows unchanged and each app line once.

  A copy that fails is not handed out. Every passing copy is kept and logged (export log), until the owner deletes
  it on the Data page.
- **Checked in the installed Excel** (the owner's real copy, read only, 28 Nov 2026):
  - all 559 formula cells of CAPY FINANCE, CAPY EXPENSES and CAPY LESSON REPORTS equal the app;
  - RECORDS M:O (2,627 rows) have no error, and neither does the slip.

  The one known difference: *revenue by subject* for a substitute's lesson (RECORDS takes the substitute's subject;
  the totals are equal), in `docs/FINANCE_TERMS.md` §5.
- **Both directions tested: round trip with the owner's real files (28 Nov 2026):** importing the newest updated copy as a preview changed nothing (18 tutors, 217 courses, 9 rates, 2,635 pay rows, 74 salary payments all the same; salary and money checks equal). On a temporary copy of the database, 8 changes typed and saved in the installed Excel (a student's note and currency, a course rate, healthy hours, a starting balance, teaching hours, a lesson row, a salary payment, an expense) all arrived; importing again changed nothing; exporting again gave CHECK OK; importing that export added nothing twice. The temporary copies were deleted.
- **A copy of a copy:** the owner may use an updated copy as the next workbook to import and export. Nothing is
  written twice: lessons by "App #…", WORKFLOW lines by their mark, NTD rules by their new form, sheet names
  (CAPY BILLED MONEY → CAPY FINANCE).

## 3.5 The 0.13 change, as an example of the integration: each student's currency

- **Why (owner, 28 Nov 2026):** a group class based in Taiwan pays in **NTD**; the others pay in IDR. The student table
  had no currency, so:
  - the Excel decided NTD **per lesson row** from the account it was paid into (RECORDS M, N, the slip);
  - the app guessed it on import.
- **What changed, on both sides:**
  1. **The Excel:** Setup **AA** "Currency of S and T (IDR / NTD)" with a **dropdown**. It was the only free column
     next to the table; inserting a column would have shifted the owner's formulas.
  2. **The export** writes each course's currency into AA.
  3. **The import** reads AA (empty = guessed as before).
  4. **The NTD rule:** RECORDS M6 (price used), N6 (admin fee) and SLIP B15 ("(NTD)" lines) convert with the rate
     when AA is **NTD**, not when it is **IDR**; only an empty AA uses the old account rule.
  5. **A price written into a lesson row** is now needed only for a substitute's lesson (in the course's currency);
     an NTD course paid into a rupiah account is converted by the Excel itself.
  6. **The web app** shows the currency: an NTD badge in the Students list, the currency on the student's page, IDR /
     NTD in the course form.
- **Checked:** 1 course NTD, 216 IDR; the Excel equals the app (559 of 559); no error in RECORDS or the slip.
- **Since 29 Nov 2026** the owner's file has the currency column in **AD** (three Setup columns were inserted after P,
  part 2.1a); export, import and the NTD formulas follow it by its header.
- **To change it later:** in the app, the student → Edit course → Currency. Or in the Excel, Setup AD (AA in a file
  without the Q:S insert) → the dropdown, then import that copy.

## 3.6 The practice copy

Data → *Include the practice data* → Download gives `excel/exports/practice/…_practice.xlsx`, marked **PRACTICE
COPY**, with the made-up data in every sheet, to try how the sheets work together. The real copy (and
`update_excel.bat`) never holds practice data, and practice data never goes into the OneDrive file. Never move a practice copy
into the Financial Management file.

---

# Part 4. Guideline

## 4.1 The owner's rules for every change

From `CLAUDE.md`, `CLAUDE-Ansell.md` (v2.4) and `docs/DECISIONS.md`:

- **The PC:** nothing installed in Windows, no PATH or registry change; Python libraries only in `.venv`, tools only
  in `.tools`; the PC is never a server.
- **Money:** only free services; Vercel Hobby only while use is non-commercial.
- **Privacy:** personal data stays in the app's database and the owner's files, never in chat, logs, docs, tests or
  commits; tests and screenshots use made-up data.
- **The Excel:**
  - **never left behind:** every change also goes into the updated copy and its check; `update_excel.bat` must say
    CHECK OK after every build;
  - never re-save a workbook with a library; never change the owner's own workbook;
  - **one Excel file, one place:** only the updated copy, downloaded only on the Data page, only by the admin tutor;
    since 0.17 the same update is also written by itself, after its check, into the one Excel file in OneDrive;
  - the app lets people type only what the Excel lets them type; automatic columns use the Excel's rules;
  - practice data never goes into the real copy.
- **Words:** finance terms in Finance and the Excel; the owner's RECORDS / SETUP / LESSONS words kept;
  `docs/FINANCE_TERMS.md` kept current for the later move into the Financial Management Excel.
- **Other projects:** Financial Plan Automation is read only (its CapyCourse part); its files are never written. The
  reference site is never copied (name, look, texts).
- **How to work:**
  - study and ask first; plain words, click-by-click steps;
  - one milestone at a time, then stop for the owner's check;
  - preview before saving, Undo, never bulk-delete, a safety copy before big data changes;
  - examples in fields, switches, chips, lists with add / edit / remove;
  - a jump-to picker on month / week pages; no money or status button without its review on screen.
- **Releases:** no commits or pushes until the owner says the build is done (`release.bat` saves on the PC).

## 4.2 How it is built, and how to move it

- **Code:** Python 3.12, Flask. Locally SQLite (`data/capy.sqlite3`); built for Postgres (Neon) online via
  `DATABASE_URL`, not used yet.
- **Where things are:**
  - one stylesheet `capy/static/app.css`; texts in `capy/i18n/en.json` + `id.json` (same keys, tested);
  - the menu is defined once in `capy/templates/_nav.html`;
  - the edit engine `capy/edit.py` (preview, save, read-back, change log, Undo, who may edit);
  - the money rules `money.py`, `tutor_pay.py`, `money_overview.py`;
  - the Excel: `excel_export.py` (copy + check), `excel_money.py`, `excel_reports.py`, `excel_expenses.py`,
    `excel_slip.py`, `excel_workflow.py`; the import `importer.py`;
  - the change notes and the two logs: `change_notes.py` (snapshot, diff, import note, export note);
  - the Setup and RECORDS column layout found by header: `setup_layout.py`;
  - the Excel file in OneDrive (0.17): `onedrive.py` (sign-in, Graph) and `onedrive_sync.py` (timer, update,
    check, import, undo);
  - also `learning.py`, `monthly_report.py`, `practice.py`, `backup.py`.
- **Folders:**
  - `capy/`, `tests/` (157 automatic tests on 1 Dec 2026), `scripts/`, `docs/`;
  - **private, never committed or uploaded:** `data/`, `excel/`, `materials/`, `.env`;
  - **rebuilt on a new PC:** `.venv/` (from `requirements.txt`, fixed versions) and `.tools/` (portable git).
- **Double-click files:**
  - `start.bat` (the app), `test.bat`;
  - `update_excel.bat` (the copy + CHECK OK);
  - `release.bat` (tests → privacy check → saves the version in git → uploads once GitHub is connected);
  - `github_signin.bat` (once: browser sign-in to GitHub, makes the private repository and uploads; the sign-in is
    kept encrypted in `.tools\gcm-store`, not in Windows; `docs/GITHUB_SIGNIN_EXPLAINED.md`).
- **Moving to another PC:**
  1. Copy the whole folder, including the private `data/`, `excel/`, `materials/` and `.env` by hand (they are not on
     GitHub).
  2. Make `.venv` again from `requirements.txt`; put portable git in `.tools/`.
  3. Run `test.bat`, then `start.bat`.
- **Moving the OneDrive sync:** the sign-in, link and file are private settings in the database (`data/`), not in
  backups; on another PC, sign in and choose the file again (Data → Excel file in OneDrive). Its backups for Undo
  are in `excel/onedrive/`.
- **Free services:** ExchangeRate-API (free), Gmail, WhatsApp links; Microsoft Graph for the one OneDrive file (free).
  Prepared, not used: Vercel Hobby, Neon (`docs/ACCOUNTS.md`, `docs/ONLINE_STORAGE_EXPLAINED.md`).

---

# Part 5. Version log and backlog

## 5.1 Version log

| Version | Date | What |
|---|---|---|
| 0.1–0.4 | 25–26 Nov 2026 | Foundation (people, courses, prices), schedule and lessons, paying before the lesson, several courses, the updated Excel copy |
| 0.5–0.6 | 27 Nov 2026 | Tutors' pay, bonus / correction / salary payment, the salary slip in two languages, brand, slip layout |
| 0.7 | 27 Nov 2026 | Safer sign-in, phone install, daily self-check, invitations (going online on hold) |
| 0.8 | 27 Nov 2026 | Money overview (later: Finance) and its Excel sheet |
| 0.9 | 27 Nov 2026 | WhatsApp payment reminders and the payment rule, sharing lesson reports, CAPY LESSON REPORTS |
| 0.10 | 27 Nov 2026 | Finance (finance terms, one area), operating expenses and net income, free slots and weekly load, opening balances, the practice copy |
| 0.11 | 28 Nov 2026 | The monthly student report |
| 0.12 | 28 Nov 2026 | Learning: syllabus, materials, tasks |
| 0.13 | 28 Nov 2026 | Bank balances first (app and CAPY FINANCE part 1, month-end balances), each student's currency (Setup AA), the WORKFLOW sheet |
| 0.14 | 28 Nov 2026 | Import note and import log, export note (sheet WORKFLOW_CHANGE NOTE) and export log; every imported workbook and every copy kept until deleted |
| 0.15 | 29–30 Nov 2026 | Full name, WhatsApp, LINE ID (Setup Q:S, both ways); Setup columns found by header; one full name = one student (joins / splits in the import note); lessons and RECORDS by full name; RECORDS Z Slip number |
| 0.16 | 30 Nov 2026 | Slip number on the tutor's month page; WORKFLOW_CHANGE NOTE explains Setup Q:S and RECORDS Z with the workbook's own letters; the rate allowance of the copy check tested (Net income fixed) |
| 0.17 | 2 Dec 2026 | The Excel file in OneDrive (G12): Microsoft sign-in, the shared folder's file kept up to date by itself (typed times, Update now / Check now, Excel edits pause until imported, Undo); two children with one nickname, lessons follow a corrected full name, no bracket for repeated rows; replaces the first 0.17 (PC folder, preview) |

Every version in detail: `VERSION_LOG.md` (also in the app under *What's new*). Milestones: `docs/milestones/`.
Problems and how they were handled: `docs/ISSUES.md`. Choices and why: `docs/DECISIONS.md`.

## 5.2 Backlog: everything the owner put aside

| # | Item | Where it came from | Notes |
|---|---|---|---|
| B1 | **Sign-up form for new students** (N4): a public page with their details, days, times, subject, trial lesson; the admin accepts or rejects | Next-milestone study; backlog 28 Nov 2026 | needs the app online (a public page) |
| B2 | **Google sign-in and Google Calendar sync** (was milestone 11; N8) | Next-milestone study; backlog 28 Nov 2026 | needs the app online and a Google setup by the owner |
| B3 | **Going online** (version 1.0): Vercel Hobby, the Neon database, a private store for payment photos, moving the data online, the app address (invitations, phone install, the 06:00 daily check) | Milestone 5; on hold since 27 Nov 2026 | only while use is non-commercial; plan and the two Vercel files to make again in `docs/ONLINE_STORAGE_EXPLAINED.md` |
| B4 | **Uploading to GitHub** | On hold since 27 Nov 2026; the owner pushes now, without the backlog and online features | `docs/GITHUB_SIGNIN_EXPLAINED.md` (`github_signin.bat`: browser sign-in, the private repository is made for you, no token) |
| B5 | **Joining the CapyCourse Excel and the control panel, with duplicate prevention** (detect or prevent a record typed twice, tell the owner) | Brief Q11a, 25 Nov 2026 | in Financial Plan Automation |
| B6 | **Moving the export into the Financial Management Excel**, and linking its BANK ACCOUNT sheet (now #REF! in this file) | Owner, 27 Nov 2026; WORKFLOW line J | in Financial Plan Automation; map in `docs/FINANCE_TERMS.md` §3. Since 0.17 the app keeps *Capy Course Management Excel.xlsx* in OneDrive up to date (G12), so that project can read it there |
| B7 | **A getting-started tour** (a few steps, skip / start) | Reference study U13 | not started |
| B8 | **A link or QRIS code with the payment details** | Reference study U4 ("later if wanted") | not started |
| B9 | **A PDF recap of figures** | Reference study U12 ("PDF later") | a PDF only: never a second Excel download |

**Out of scope (owner's brief):** AI tools (cost money), a public tutor directory or marketplace, personality tests,
certificates, Indonesian school-book lists, paid plans, paid WhatsApp / SMS / card-payment services, anything
separate for parents.

## 5.3 What the owner still has to do

1. **Type the starting balance of each bank account:** Settings → Payment accounts → Edit → the balance the bank
   shows and its date → Preview → Save. None of the three accounts has one yet, so Finance counts from 0 on the start
   date and warns about it.
2. **Connect the Excel file in OneDrive (0.17):** Data → Excel file in OneDrive → *Sign in with Microsoft* (code on
   microsoft.com/link) → *Open folder* → *Use this file* → *Import from OneDrive* → *Import now* (G12, guide part 38).
3. **Check versions 0.12 to 0.17** with the lists in `docs/milestones/M10_LEARNING.md`,
   `docs/milestones/M11_BALANCES_AND_CURRENCY.md`, `docs/milestones/M12_CHANGE_NOTES_AND_LOGS.md` and
   `docs/milestones/M13_FULL_NAMES.md`, `docs/milestones/M14_ONEDRIVE_SYNC.md`. Milestones 1–3 are still marked "built, waiting for review" in
   `docs/milestones/MILESTONES.md`. For 0.17: M14, part G12 above and user guide part 38.
4. **Full names (0.15):** fill in the missing full names, WhatsApp numbers and LINE IDs (in the app or in Setup Q:S),
   and check the Setup rows the build pointed out (same nickname with different full names; the same full name twice
   with one teacher, written "Full name (nickname)"): the row numbers are in the 0.15 closing report, not in this file.
5. **Upload to GitHub when ready:** `docs/GITHUB_SIGNIN_EXPLAINED.md` part 4 (about 1 minute, no token):
   - double-click `github_signin.bat` → Enter → *Sign in with your browser* → sign in to GitHub → *Authorize*;
   - it makes the private repository `capy-course-manager` and uploads the project;
   - from then on `release.bat` uploads each version.
6. **Before migrating:** copy `data/`, `excel/`, `materials/` and `.env` by hand; they are not on GitHub. On the
   new PC, sign in and choose the Excel file again (Data → Excel file in OneDrive).
