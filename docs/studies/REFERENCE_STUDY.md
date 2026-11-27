# Reference study: damping.asia

**Date:** 25 Nov 2026
**Purpose:** learn what the reference website does, so our app can offer the same kind of features.

---

## 1. What was found

- **Your idea:** a tutor and student course management system, with the website **damping.asia** as the reference.
  You want the full set of features, not only the look.
- **I have not opened the website,** as you asked. I don't know yet what it does, so no feature list is assumed.
- **Not everything can be seen from outside.** What a visitor or student sees is only part of the site. Tutor pages,
  admin pages, automatic e-mails or messages, and how payments work behind the scenes are only visible with the right
  account. For whatever we can't see, we design our own version.

## 2. The proposal

### Ground rules (not open for a choice)

- **Same kind of features, our own app.** We build an app that does what damping.asia does, but with **our own name,
  logo, colours, layout, texts and pictures**. We don't copy their brand, their wording, their images or their code.
  Copying those would make our app pass for theirs, and it could break their copyright.
- **Free only** (guideline rule 3). If the reference uses something that usually costs money (online card payment,
  live video classes, WhatsApp or SMS messages, large video storage), I flag it and offer a free alternative, or we
  leave it out.
- **Other people's data stays private** (rule 10). Screenshots may show real students' or tutors' names. I only
  describe **features** ("a list of students with a search box"). I never copy names, phone numbers or photos into
  docs or chat. The screenshots stay in the project and are never uploaded or committed.

### How we study it

1. You capture the pages (see Q1). The files go into the folder `materials\reference\`, which is already created.
2. I study them and write a **feature list** here: each page, what it does, and which kind of user sees it.
3. You mark each feature **M** (must-have), **N** (nice-to-have) or **O** (out of scope). That list replaces Q7 in
   `docs/archive/BRIEF_STUDY.md`.
4. I write the brief (`docs/BRIEF.md`) for your approval. After that come the milestones.

### Click-by-click: taking screenshots (for Q1 option a)

1. Open the reference site in **Microsoft Edge** and log in if needed.
2. Go to the page you want to capture.
3. Press **Ctrl + Shift + S**. A bar appears at the top.
4. Click **Capture full page**.
5. Click the **Save** icon (a floppy disk, top right).
6. Save it into this project folder: `materials\reference\`.
7. Give the file a number and a short name, for example `01_home.png`, `02_course_list.png`, `03_course_detail.png`.
8. **Optional but very helpful:** make one text file `materials\reference\notes.txt` with a line per screenshot,
   for example: `03: clicking "Join" asks for payment, then the course shows under My Courses.`

Good things to capture: the home page, the sign-up and log-in pages, the course list, one course page, the steps
of joining or paying for a course, the student's own pages (dashboard, schedule, materials, results), and, if you
have the access, the tutor and admin pages.

---

## 3. Questions

### Q1. How should I see the reference site?

- **a)** You take screenshots (steps above) and add a short note about what each button does. I never touch the
  site. *(recommended: no risk of being flagged, and you control what I see)*
- **b)** I open the site in your own browser, one page at a time and at a normal person's pace, while you watch.
  You log in yourself; I never see or type your password. This is quicker for you, but I do visit the site.
- **c)** I open only the public home page, once, and you send screenshots for the rest.

**Answer:**b, i prefer to automate the process taking screenshot is really troublesome. Unless it is really necessary to take screenshot please tell me. I try to do it

### Q2. Which accounts do you have on damping.asia? (more than one is fine)

- **a)** None: only the public pages.
- **b)** Student account.
- **c)** Tutor account.
- **d)** Admin or owner account.

**Answer:**It is none of those account, it said demo account. I can login with my google is it is necessary but let's see from the demo account first

### Q3. What will our app be used for?

- **a)** For real: my own tutoring business or centre, with real students. *(this decides hosting, privacy and
  safety from day one)*
- **b)** A practice or portfolio project, with made-up data only.
- **c)** A product to offer to other tutoring centres.

**Answer:**I have another project here D:\Claude Project\Financial Plan Automation
It is an excel file financial management system claude code project. One of the feature is for the course management named Capy Course.
You can try to refer this project BUT only on the Capy Course part, other part is unrelated and shouldn't be change, basically don't break the excel. 
On that project we also build a control panel webapp for the excel, probably after this we can integrate the damping.asia clone web along with its full function to that control panel webapp

### Q4. Our app's name

- **a)** I'll choose a name myself: ________
- **b)** Suggest a few names once the brief is written. *(recommended: the name can wait)*

**Answer:**Capy Course Manager 

---

## 4. My review of your answers (25 Nov 2026)

**What I understood**

- **Q1 (b):** you want me to browse the site, not screenshots by hand. Screenshots by hand only if really needed.
- **Q2:** the site has a **demo account**. We start with that; your Google login only if the demo isn't enough.
- **Q3:** this app is for real use. Your project `D:\Claude Project\Financial Plan Automation` already has
  **CapyCourse** in its Excel file. I may read **only the CapyCourse part**, and only read: nothing there is changed.
  Later, this app may be joined into that project's control panel web app.
- **Q4:** the app is called **Capy Course Manager**.

**What I found in the CapyCourse part (read only)**

- How the money works: every lesson has a **price per session** (by subject: English or Mandarin, and class type:
  private, group or kids). The tutor gets the **price minus an admin fee** (usually 5,000 per session; some tutors
  pay none). The admin fees are CapyCourse's income. There are **onboarding bonuses**, **salary payments** per tutor
  per month, and a monthly **salary slip** (in Indonesian, with the logo and bank details).
- The Excel file has **no weekly timetable** yet: it only records the money. So the schedule and attendance in this
  app are new; the money rules above are what this app must follow.
- The control panel is built with **Python (Flask)**, runs on **Vercel**, and keeps its data in a free **Neon**
  database. Building this app the same way makes joining them later straightforward.

**Why I can't use your own browser**

The "your own browser" route needs the Claude-in-Chrome add-on connected to this session. It isn't connected here,
and adding it means changing your Chrome, which is outside the project folder (rule 1).

**Proposal: a separate Edge window, run from the project**

- A small browser helper (Playwright) goes into the project's own `.venv`. It opens **Microsoft Edge** (already part
  of Windows) in a **separate window with its own empty profile** stored in `.tools\edge-study-profile\`. Your normal
  Edge, bookmarks and logins are not touched. Nothing is downloaded apart from the helper (about 40 MB).
- You can watch the window. I open one page at a time, at a person's pace (a few seconds between pages), and
  only the pages a demo user reaches by clicking. No automatic crawling, no fast clicking. **About 20–40 pages in
  total.**
- I log in with the demo account the site offers. If it asks for Google, I stop and ask you.
- I save a screenshot of each page into `materials\reference\` (never uploaded or committed) and write the feature
  list here.
- After the study, the profile folder is deleted. The helper stays only if we use it later to test our own app.

### Q5. May I set up the Edge study window as described above?

- **a)** Yes. *(recommended)*
- **b)** No: I'll take screenshots by hand.

**Answer:**a) Yes, make sure it works within my guideline. Nothing on user / my OS. Works only inside the virtual isolated environment

---

## 5. What the reference does (studied 25 Nov 2026)

**How it was studied:** a separate Edge window, its profile inside `.tools\` (deleted afterwards), 27 pages, about
4 seconds between steps. Sign-in with the site's own **"Try demo"** button (no account, data reset daily), and the
demo's student code for the student and parent portals. Nothing was uploaded, saved or sent on the site.
Screenshots and page text: `materials\reference\` (private, never committed).

**What it is:** an Indonesian platform for private tutors and tutoring centres. Three portals: **teacher**
(including the owner of a centre), **parent** and **student**. Menu at the bottom on the phone: Home, Schedule,
Students, Tutor Team, Tools. Languages: Indonesian, Malay, English. Can be installed from the browser to the home
screen. Paid plans (Premium, Team).

**Proposal column:** **M** = in the first version · **N** = later milestone · **O** = leave out.
**Cost:** ✅ free · ⚠️ costs money or has free limits I must check first.

### A. Signing in

| # | What the reference does | Who | Proposal for Capy Course Manager |
|---|---|---|---|
| A1 | Teacher signs in with Google or e-mail; a demo account without sign-up | Teacher | **M**: admin tutor and tutors sign in (e-mail + password; Google sign-in **N**). ✅ |
| A2 | Student signs in with a **student code** from the teacher; parent with a 6-digit code or own account | Student, parent | **M**: one login for student/parent (your answer): the code from you, plus a password they set. ✅ |
| A3 | Language picker (ID / MS / EN), changeable in the profile | All | **M**: English and Indonesian. ✅ |
| A4 | "Install app" to the phone's home screen | All | **N**: same, no app store. ✅ |

### B. Teacher's home page (dashboard)

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| B1 | Cards: active students, sessions today, sessions this month, income this month | Teacher | **M** ✅ |
| B2 | Payment summary: due today, due soon, waiting, late, lessons on hold | Teacher | **M** ✅ |
| B3 | Next lesson with a "Start session" button; active students with progress (e.g. 2 of 8 sessions) | Teacher | **M** ✅ |
| B4 | "Free slots" hints (e.g. Monday 08–16 still free) and weekly load (4 of 30 healthy hours) | Teacher | **N** (simple counting, no AI needed) ✅ |
| B5 | AI chat box and "AI daily brief" | Teacher | **O** ⚠️ AI services cost money |

### C. Schedule

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| C1 | Weekly view, today's lessons, each student's fixed weekly days and times | Teacher | **M** ✅ |
| C2 | List of past lessons **not reported yet** | Teacher | **M** ✅ |
| C3 | Google Calendar sync; reminders 1 day / 1 hour / 15 min before | Teacher | **N** (Google Calendar is free, needs a Google setup) ✅ |
| C4 | Student sees the coming lessons (view only, no confirm button) | Student | **M, improved**: the student **confirms** each coming lesson (your wish). ✅ |
| C5 | — (not in the reference) | All | **M**: each user picks the time zone **GMT+7** or **GMT+8**; one lesson, shown in both. ✅ |

### D. Students

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| D1 | Student list with status **Active / On break / Stopped**, break by date range, download as Excel | Teacher | **M** ✅ |
| D2 | Add student: name, level, parent name, WhatsApp, e-mail, address, siblings, teacher, start date, birth date, notes, weekly days and times, subjects | Teacher | **M** ✅ |
| D3 | Billing type per student: monthly, package (e.g. 12 sessions), per session, per period; group rate; extra programs | Teacher | **M**, using your CapyCourse rules: price per session by subject and class type (private / group / kids), the tutor's pay = price − admin fee. ✅ |
| D4 | Student page tabs: Summary, Sessions, Session notes, Syllabus, Attendance, Exercises, Portfolio, Album, Messages | Teacher | **M**: Summary, Sessions, Attendance. **N**: Syllabus, Exercises, Messages. **O**: Portfolio, Album. |
| D5 | Monthly summary and student report as PDF; "share with parent" | Teacher | **N** ✅ |
| D6 | Indonesian curriculum and school-book lists, Islamic subjects | Teacher | **O**: our own subject list (English, Mandarin …) in the settings. |
| D7 | Personality and learning-style tests, testimonials sent automatically at 20 / 50 sessions | All | **O** |

### E. Lessons and attendance

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| E1 | Report a lesson: topic, subject, minutes, star rating, notes, homework | Tutor | **M** ✅ |
| E2 | Attendance per lesson; "log a missed session"; "fill a month of attendance" | Tutor | **M**: the tutor confirms attendance (your wish). ✅ |
| E3 | Share the lesson report by WhatsApp (opens WhatsApp with a ready message) | Tutor | **N** ✅ (a link, no paid WhatsApp service) |

### F. New students (sign-up)

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| F1 | Public sign-up link; parents fill in a form you set up (required fields, days, times, subjects, trial class); you accept or reject | Owner | **N** ✅ |

### G. Money

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| G1 | Invoices: monthly, or one per lesson automatically | Owner | **M** ✅ |
| G2 | Month summary: billed, paid, unpaid, outstanding per student / subject / month; PDF recap; Excel (CSV) | Owner | **M** (summary + Excel), **N** (PDF). ✅ |
| G3 | Student sees the tutor's bank or e-wallet details (and a QRIS image), the unpaid invoices and the payment history | Student | **M** ✅ |
| G4 | Student **uploads the transfer proof** (JPG/PNG, max 5 MB, with a note) on the invoice; teacher checks it and marks the invoice paid | Student → owner | **M** ⚠️ needs file storage: free limits to check |
| G5 | Reminder timeline (3 days before, due day, 3 / 7 / 14 days late) and payment policy (keep teaching / warn / pause lessons) | Owner | **N** ✅ (in-app + WhatsApp link) |
| G6 | Operating expenses and net income | Owner | **N** ✅ |
| G7 | — (not in the reference) | All | **M**: amounts in **IDR or NTD**; the other currency shown small at the bottom right of every amount field, with a free daily rate. ✅⚠️ rate service to check |

### H. Tutor team (owner only)

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| H1 | Tutor list: invite, edit, deactivate; rate per session | Owner | **M** ✅ |
| H2 | Assign students to tutors; "students without a tutor" warning | Owner | **M** ✅ |
| H3 | Activity per tutor: sessions recorded, lessons not reported | Owner | **M** ✅ |
| H4 | Payroll: sessions × rate per tutor, editable before saving | Owner | **M, improved** with CapyCourse rules: admin fee (5,000 by default, some tutors none), onboarding bonus, salary payments, still to pay, monthly **salary slip** (Indonesian). ✅ |
| H5 | Team documents, "relationships" | Owner | **O** for now |
| H6 | Each tutor sees only their own students and lessons | Tutor | **M** ✅ |

### I. Student / parent portal

| # | What the reference does | Who | Proposal |
|---|---|---|---|
| I1 | Home: next lesson, progress, attendance %, latest score | Student | **M** ✅ |
| I2 | Lesson reports (sessions), tasks, materials, grades, certificates, practice questions, messages | Student | **N**: lesson reports, materials, tasks. **O**: certificates, practice questions. |

### J. Public and extra parts

| # | What the reference does | Proposal |
|---|---|---|
| J1 | "Find a tutor" public directory with map, filters, lesson requests, reviews | **O**: Capy Course is one school, not a marketplace. |
| J2 | Teacher's public profile page, brand microsite, teacher card | **O** (maybe later: a simple sign-up page for Capy Course) |
| J3 | AI teaching toolkit (make materials, questions, reports) | **O** ⚠️ AI services cost money |
| J4 | Teacher training, certificates, invite friends, paid plans | **O** |

### What we add that the reference doesn't have

1. Student **confirms** coming lessons (C4).
2. **IDR / NTD** with the converted amount shown under the field (G7).
3. **GMT+7 / GMT+8** per user (C5).
4. CapyCourse **admin fee, bonus, salary payments and salary slip** (H4).
5. Later: the link with the CapyCourse Excel file and the control panel, with **duplicate prevention** (your answer to
   Q11 in `docs/archive/BRIEF_STUDY.md`).

### Q6. Is the proposal column right?

You said you follow my recommendation for the start. Change any **M / N / O** in the tables above if you disagree;
otherwise answer "ok".

**Answer:**Yes correct.

---

## 6. Second study: how the screens work (UI / UX), 26–27 Nov 2026

**How:** the same separate Edge study window, demo account only, nothing typed into their forms, nothing saved or
sent. 43 pages captured in phone size (all main tutor pages, Finance, Expenses, Reminders, Profile with payment
information, the whole Tutor Team with every tab and the invite form, the parent's How to pay). After about 50 page
visits most new pages stopped loading (also at 8 s between steps): very likely the site slowing us down, so the study
was **stopped on purpose** (no risk of being flagged). Not captured: the add-session and add-student forms, the
student page tabs, the parent portal pages after sign-in, the PC versions of the Team pages. Captures:
`materials\reference\crawl_2\` (private).

### Patterns found (to follow in our own look)

| # | Pattern | Where they use it | In Capy Course Manager |
|---|---|---|---|
| U1 | **Fields show an example inside them** ("e.g. BCA, Mandiri, BRI", "1234567890", "Name as on account"); optional fields say "(optional)" | every form | **Applied** to every form (shared form) |
| U2 | **Switches** for on / off choices (show in directory, accepting students) | profile, settings | **Applied**: every yes / no field is a switch |
| U3 | **Chips** to pick one of a few choices (session length 30/45/60/90/120, score display, levels) | profile, add student | **Applied** to small choices (currency, class type, status, length, day, time zone, attendance, sessions) |
| U4 | **Payment details** = bank name, account number, account holder (+ optional link, instructions, note, QRIS) | profile → payment information | **Applied** as a list of accounts with those fields; link / QRIS later if wanted |
| U5 | **How to pay** per bill: amount, status, the account with a big number and **Copy account number**, holder, note, upload proof | parent → Payments | **Applied** on our Pay page (cards + Copy number) |
| U6 | **List page header**: back arrow, title, short subtitle, round **+** button for adding | expenses, students, team | **Applied**: the add button sits in the page header with a + |
| U7 | **Number cards** 2 × 2 with icon and coloured value (income green, unpaid red) | home, finance | Already (Home); colours by meaning applied |
| U8 | **Status chips row** you can tap (due today / upcoming / waiting / overdue / on hold) | home, finance | **Applied** on Home: proofs to check · not paid coming · no show · paid this month |
| U9 | **Quick access tiles** (icon grid to every section) | home | **Applied** on the admin tutor's Home |
| U10 | **Month switcher** ‹ Nov 2026 › + total card above lists | finance, expenses, payroll | Planned with milestone 4 (pay) and the finance summary |
| U11 | **Bill cards** with status pill and an action (Send reminder) | finance | Planned with reminders |
| U12 | **Downloads** as clear buttons (PDF recap, Excel CSV) | finance | Already (Excel download); PDF later |
| U13 | **Getting started tour** (9 steps, skip / start) and a "Getting started guide" | home, profile | Planned (after the main features) |
| U14 | **Install to home screen** banner | everywhere | Planned (milestone 5) |
| U15 | **Team tabs**: Tutor · Activity · Relationships · Student · Docs · Finance · Payroll · Settings; invite = name, phone, e-mail | tutor team | Our Tutors page; payroll in milestone 4 |

Their brand, colours, texts and pictures are not copied (ground rule in section 2).
