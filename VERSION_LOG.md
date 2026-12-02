# Version log

Every version of Capy Course Manager, newest first, in plain words. The app shows this list under **What's new**.

## 0.17 · 2 Dec 2026 · The Excel file in OneDrive, kept up to date by itself
- Data → Excel file in OneDrive (new): sign in once with your Microsoft account (a short code on microsoft.com/link), open your shared folder and choose "Capy Course Management Excel.xlsx". From then on the app writes every change made in the app into that file by itself: same file, same link, and OneDrive keeps every older version.
- You choose the times: "Update the file every … minutes / hours / days" (only when something changed in the app) and "Check for Excel edits every … minutes / hours / days", each with an on / off switch, plus Update now and Check now.
- Edits typed in the Excel itself (by you or someone you shared the link with, in Excel online or on the phone) are never written over: the updates pause, the Data page and your Home show a red card, and Import from OneDrive shows the usual preview; after Import now the updates go on.
- Safety instead of a preview: every update is first made on a copy and checked (nothing is written if the check fails), the file is only written if nobody saved it in the meantime, each update is in the Export log ("OneDrive") with its change note, and Undo last update puts the file back.
- Import: Import from OneDrive reads the file directly (no download by hand); choosing a downloaded file stays under "Other ways".
- Students: two children with the same nickname at the same tutor stay two separate courses; when a Setup row gets another child's full name, that tutor's lessons follow the new name (shown in the import note as "Lesson rows renamed"); two Setup rows that repeat each other count as one course, and the Excel no longer adds "(nickname)" to their name.
- Replaced: the first 0.17 (the file found through the OneDrive folder on this PC, updated only after a preview). The sign-in and the folder link stay on this PC (never in backups).
- Fixed (2 Dec 2026, same day): importing a file that still had a student's old name could set renamed lessons back to the old name; every import now keeps all corrected names. A save by Excel itself (when the file is only opened) no longer pauses the updates, a file open for editing somewhere is tried again every 2 minutes, the download no longer reported "sign-in ended" by mistake, and an update OneDrive refused no longer leaves its two work copies on this PC.
- User guide: part 38 rewritten, part 7 (import).
## 0.16 · 30 Nov 2026 · Slip number in the app, WORKFLOW explains the new columns
- Tutors' pay: each salary payment on a tutor's month page now shows its slip number (e.g. CC-2026-11-RUDI), the same as on the slip and in RECORDS column Z. Tutors see it on My pay too.
- In your Excel: the sheet WORKFLOW_CHANGE NOTE explains the new Setup columns Q, R, S (full name, WhatsApp, LINE ID; one full name = one student) and RECORDS column Z (Slip number), and its explanations now name the columns where they really are in your workbook (e.g. payment accounts AY:BC, settings AF18-AF26).
- Fixed: the check of an updated copy now also allows for yesterday's NT$ rate in the Net income line (found by a new automatic test).
- Fixed: on a tutor's month page, a correction typed in the app showed the student's nickname while the lessons showed the full name, so "Per student" listed the child twice. Both now use the full name, like the Excel.

## 0.15 · 29 Nov 2026 · Full name, WhatsApp and LINE ID; lessons by full name
- Students: each student now has a full name, a WhatsApp number and a LINE ID besides the nickname (Edit student). The students list and the student's page show the full name under the nickname, and the search finds both.
- One full name = one student: two Excel rows with the same full name are one child with two courses; the same nickname with two different full names is two children. A course can keep its own nickname ("Nickname with this tutor").
- Import: the app reads your new Setup columns Q (Full name), R (WA Number) and S (LINE ID), and finds every other Setup column by its header, so inserting columns no longer breaks the import. The import note shows which students are joined (same full name) or split (different full names). A joined student is kept, inactive, with a note; nothing is deleted.
- In your Excel (the one updated file, Data page): Setup Q:S are filled from the app; the lesson rows of CAPYCOURSE LESSONS and RECORDS use the full name (your older rows are changed to it in the copy), with "Full name (nickname)" when one child has two courses with the same tutor. The student dropdowns, the price lookups, the salary slip and CAPY FINANCE follow the full name.
- RECORDS, SALARY PAYMENTS: a new grey column Z "Slip number (automatic)" right after Paid from shows each payment's slip number (the same as SLIP B5, e.g. CC-2026-11-RUDI). Note is now AA and Entered by AF; the summary stays at AG. The app finds these columns by their header, so older files keep working.
- Fixed: the check of an updated copy no longer fails only because the NT$ rate changed since the day before.
- Fixed: an Excel copy saved by Excel itself could get the slip's tagline and contact lines twice, and Excel then refused to open the next copy; the slip's settings cells followed the old column letters.

## 0.14 · 28 Nov 2026 · Import note, export note, import log and export log
- Import note: before you import, the preview lists item by item what the import changes in the app: new, changed (before → after) and removed (only lesson rows and salary payments deleted in the Excel). Tutors, students and courses are never removed by an import.
- Import log (Data page): every import is kept, newest first, with the workbook as you imported it and its note. Open a note, download the workbook, or delete it (one at a time, after a confirm page).
- Export note: each updated Excel copy is compared with the previous export. The copy's WORKFLOW sheet is now called WORKFLOW_CHANGE NOTE and lists below your lines what changed (CATATAN PERUBAHAN), one line per change.
- Export log (Data page): every updated copy is kept (no longer only the newest), with its number, date, who made it, real or practice copy, size and its note. Download or delete each one (one at a time, after a confirm page).
- Copies made before the logs are listed too, so you can delete the ones you don't need.

## 0.13 · 28 Nov 2026 · Bank balances first, the students' currency, the WORKFLOW sheet
- Finance → Overview now starts with your bank balances: the total current balance and each account's current balance. An account without a starting balance is marked, with a note on how to type it (Settings → Payment accounts → Edit).
- Finance → Cash & accounts starts with each account like your BANK ACCOUNT sheet: starting balance (with its date) + total deposits − total withdrawals (salaries and operating expenses) = current balance, the total of all accounts, and a new table: the balance at the end of each month of the year.
- The words are those of your BANK ACCOUNT sheet: Starting balance, Total deposits, Total withdrawals, Current balance (were Opening balance, Cash in, Balance now).
- Students: each course shows its currency (IDR or NTD) in the students list and on the student's page.
- In your Excel (the one updated file, Data page): CAPY FINANCE now starts with part 1 ACCOUNT BALANCES (the same words, the total current balance and the balance at the end of each month, all formulas); the other parts follow as 2 to 7.
- CAPYCOURSE SETUP has a new column AA "Currency of S and T" with a dropdown (IDR / NTD) for every student; it comes back with the next import. RECORDS (price used, admin fee) and the salary slip's "(NTD)" lines now follow the student's currency instead of guessing it from the account paid into.
- The WORKFLOW sheet explains the newer sheets (CAPY FINANCE, CAPY EXPENSES, CAPY LESSON REPORTS, the new Setup blocks, the Financial Management sheets, the practice copy) and the steps with the app, below your own lines, which stay word for word.

## 0.12 · 28 Nov 2026 · Learning: syllabus, materials, tasks
- Learning: every student course has its own Learning page (the student's page → Learning) with three tabs: Syllabus, Materials and Tasks.
- Syllabus: the student's own list of units, in order. Add, edit, remove (Undo) and move them up or down. "Copy from another student" copies their units and materials to save typing; the two lists are separate afterwards. A unit is done once a lesson report names it (new field "Unit taught" in the report); the page shows "3 of 12 units done" and the dates each unit was taught.
- Materials: links to worksheets, books, videos or websites (Google Drive, YouTube …), optionally per unit. Only links: nothing is stored in the app.
- Tasks: give a task (what to do, due date, a link); the student hands it in (with a note and a link to their work); you score it from 0 to 100 with a comment. To do, Late, Handed in, Scored; the course's average score.
- Your Home and the tutors' Home: "Tasks to score". Students: "My learning" in the menu and "Tasks to do" on their Home.
- The monthly report also shows the units covered that month, each course's syllabus progress, and the month's tasks with their scores and the average.
- In your Excel (the one updated file, Data page): CAPY LESSON REPORTS has a Unit column and three new parts: SYLLABUS UNITS, SYLLABUS PROGRESS (units done, in total, done %) and TASKS AND SCORES (with the course average), all as formulas.
- Practice data: a practice syllabus (one copied from the other), materials, and tasks in every state.

## 0.11 · 28 Nov 2026 · Monthly student report
- Monthly report: one A4 page per student and month, with your brand (logo and colour as on the salary slip), in English or Indonesian: the courses, attendance (present / absent / excused, sessions), every reported lesson (date, subject, tutor, attendance, topic, homework; the tutor's notes stay inside) and the month's payments (revenue, paid, outstanding; "Show payments" can hide them). Print / save as PDF.
- Students → Monthly reports: every student with lessons reported in the month, with Open, Share (WhatsApp) and when it was shared; "Not shared yet" shows who is left. Undo after sharing.
- On each student's page: Monthly report. A tutor sees their own students and only the lessons they taught, without payments.
- Students: My monthly reports (in the menu), their own months.
- In your Excel (the one updated file, Data page): CAPY LESSON REPORTS has a new part "PER STUDENT PER MONTH" (lessons, present, absent, excused, sessions as formulas on the lesson rows, and when the report was shared).
- Practice data: monthly reports, one already shared.

## 0.10 · 27 Nov 2026 · Finance (one area, finance terms), operating expenses, free slots and weekly load
- Money is now Finance: one area with one header (Month | Year and the period, kept when you change tabs) and five tabs: Overview, Revenue, Receivables, Expenses, Cash & accounts. Finance terms throughout: Revenue (was "students paid"), Tutor fees, Gross profit (was "CapyCourse kept"), Operating expenses, Net income, Cash received, Outstanding, Prepaid, Salaries payable; each line shows the RECORDS word it comes from.
- Overview: four key figures and the income statement (Revenue − Tutor fees = Gross profit − Operating expenses = Net income), for a month or the 12 months of a year; the operating figures and the account balances. Every figure opens the tab that explains it.
- Revenue: by kind (lessons, bonuses, corrections), by tutor, by subject, by student, and every transaction of the month (price, tutor fee, from the app or the Excel).
- Receivables: what each student still owes, by age (0–7, 8–30, over 30 days), for the period or all open items; Send payment reminders opens Payments → Reminders.
- Expenses (only for you): operating expenses per month or year, with a category (Rent, Internet & phone, Teaching materials, Marketing, Transport, Bank fees, Other; change the list in Settings → Expense categories), what for, the amount and the account. Add, edit, remove, and Undo. An expense paid from the NTD account is counted in rupiah.
- Cash & accounts: cash received per account and every payment, the prepaid lessons, and each account's balance (cash in − salaries paid − operating expenses).
- Account balances: give each account its opening balance from your bank and the date of it (Settings → Payment accounts → Edit); Finance shows the balance now = opening balance + cash received − salaries paid − operating expenses after that date, so it can be compared with your bank. In the Excel: Setup BH:BJ (typed there too) and CAPY FINANCE part 4.
- The Excel sheet CAPY BILLED MONEY is now called CAPY FINANCE.
- Data → Download updated Excel has a switch "Include the practice data": a practice copy (…_practice.xlsx, PRACTICE COPY) with the made-up tutors, students, lessons, payments, expenses and reports in every sheet, to see how the sheets work together. Your real copy stays without them.
- Teaching hours: on each tutor's page (and in a tutor's own Profile) the days and times they can teach, e.g. Monday 14:00–20:00.
- Schedule → Free slots: per tutor the free times of the week and the load ("24 of 30 hours", green / orange / red), a week picker and a subject filter for placing a new student. Tutors see their own card, and their Home shows this week's hours.
- Settings → School details: healthy hours per week (30 to start). A weekly time outside the tutor's teaching hours, or over the healthy hours, gets a note in its preview (it can still be saved).
- Practice data now also has lesson reports (topic, homework, notes), expenses and teaching hours, to try the new parts; never in the Excel, removed with the rest.
- Checked in Excel itself: "Cash received" in CAPY FINANCE was 0 in Excel (your RECORDS shows 0 instead of ✓ when no day is typed) and lessons without a subject were missing there; both fixed. A correction with Received ✓ now counts as received, like your Excel. Excel and the app give the same number in every formula cell (with the same NTD rate).
- In your Excel (the one updated file, Data page): CAPY FINANCE (was CAPY FINANCE) in the same order and words as Finance (1 the income statement per month, with operating expenses and net income; 2 revenue by subject; 3 by student; 4 cash by account with operating expenses and balance; 5 receivables with their age; 6 operating expenses by category; 7 from the app); a new typed sheet CAPY EXPENSES (you can type expenses there too and import the file); Setup BB5:BF105 the teaching hours and AC26 the healthy hours. The old and new words are listed in docs/FINANCE_TERMS.md.

## 0.9 · 27 Nov 2026 · Payment reminders, the payment rule, sharing lesson reports
- Payments → Reminders: today's payment reminders in one list, one card per student: 3 days before and on the day for a coming lesson not paid, and 3, 7 and 14 days late for a lesson that took place and is still owed. Send each with WhatsApp (a ready message in their language) or copy it, then Mark as sent (Undo works). Students who owe with nothing due today can be reminded now. Nothing is sent by itself.
- The payment rule (Settings → Payment settings): when lessons are still owed for more than 3 / 7 / 14 / 30 days: keep teaching, warn (a notice for the student, a badge for the tutor, a count on your Home) or pause lessons (their coming lessons show "Paused · payment overdue" until they pay; nothing is deleted).
- Students can now pay lessons that already took place on the Pay page (marked "already took place").
- Share with student: on a reported lesson, the tutor or you send the report to the student's WhatsApp (date, subject, attendance, topic, homework; the tutor's notes stay inside). The lesson shows when it was shared.
- One account per student, also used by the parents: the separate "Parent's name" is gone from the student form and page (anything typed there before stays hidden, not deleted).
- "Who still owes" now points to the one Reminders list instead of having its own reminder button.
- In your Excel (the one updated file, Data page): a new sheet CAPY LESSON REPORTS with every reported lesson (formatted, with filters); CAPY BILLED MONEY part 7 (reminders sent, students overdue); Setup AC23-AC25 the payment rule, its days and the reminders (you can type them in Excel too).
## 0.8 · 27 Nov 2026 · Money overview
- Money (new in the menu, only for you): what the lessons brought in, what came in, what Capy Course kept and who still owes, with the same rules and words as your Excel's RECORDS ("PER MONTH" and money per account).
- This month: billed, received, still owed and CapyCourse kept at a glance; the month's lines like the Excel (students paid, teachers' pay, bonuses, kept, sessions, teachers, students, salaries paid, still to pay); money in per account; paid in advance; no shows. Choose any month with the calendar button.
- Year: the 12 months side by side like RECORDS, plus billed per subject and per account.
- Per student: lessons, billed, paid and still owed, for a month or the whole year.
- Who still owes: the unpaid lessons per student, oldest first, with a ready WhatsApp reminder in their language.
- In your Excel: the updated Excel file now has the sheet CAPY BILLED MONEY, formatted like a report (per month, per subject, per student, per account, who still owes, what only the app knows). Its numbers are formulas on RECORDS, so they stay right when you type lessons in Excel. It is downloaded only on the Data page (only by you), like the rest of the Excel copy; no other page has an Excel download (the Students page's list download is gone too: the students are in the Excel copy).
- "Billed" counts the lessons that took place; a lesson paid before it takes place shows as "paid in advance" until it takes place, so nothing is counted twice.
- The import now also checks the money against your Excel (RECORDS rows 114-117). For your file: the same in every month of 2026.

## 0.7 · 27 Nov 2026 · Ready for real use: safer sign-in, phone install, daily self-check, invitations
- Safer sign-in: besides the 15-minute wait after 5 wrong passwords, one phone or PC that fails 20 times waits 15 minutes, so nobody can try sign-in codes without end.
- Install on the phone: the app can sit on the home screen with your logo and open like an app (Android, iPhone, PC). Profile → Install on your phone shows how. Without internet it shows a friendly "You are offline" page; nothing private is kept on the phone.
- Daily self-check: once a day the app checks that the database answers, today's exchange rate is there, the lessons are made a week ahead and the free limits are far away. Something wrong: a red card on your Home and one e-mail to you. Settings → Self-check shows the last result and has Check now.
- Invite tutors and students: on each person's page, Invite makes a ready message in their language (the app's address, their sign-in code, how to choose a password and install the app) to send with WhatsApp or copy. Settings → Brand has a new App address for it, filled in once the app is online.
- The updated Excel copy: only the newest copy stays in excel/exports; older ones are removed once the new one passed its check.
- Going online is prepared but on hold (your choice): where the data and photos will go is written down in docs/ONLINE_STORAGE_EXPLAINED.md.

## 0.6 · 27 Nov 2026 · Choose any month, pay only after checking, your brand, a slip you arrange
- Choose any month: on Tutors' pay, a tutor's month and the Schedule, tap the month (calendar button) to jump to any month of any year; ‹ › still move one step. Coloured dots show months with salary still to pay (red), all paid (green) or before the start date (grey). My pay shows the years as buttons.
- Safer salary payments: the Tutors' pay list no longer has a direct "+ Salary payment" button. Tap "Check and pay": the tutor's month shows how the salary is made, one line per student with whether the students paid those lessons, every lesson, and at the bottom "Pay this salary" with a short checklist. The payment form shows the month again, with the tutor and month fixed, and warns when the amount is more than still to pay.
- Other safety checks: accepting a payment proof now needs you to choose the account it was paid into (no account is picked for you); removing a payment account or the logo asks first.
- Your brand: Settings → Brand holds the logo, the school name, the app's name, a tagline, a contact line and the main colour (six colours, each checked for easy reading). The logo shows at the top of every page, on the sign-in page, in the browser tab and on the slip. Your Excel slip's logo is already in.
- The salary slip now looks like the Excel slip: the title with the logo on the right, the thick line, small labels above bold values, the grey table with 25 lines, the double line above the totals, the signature on the right, Arial. It prints on one A4 page.
- Arrange the slip: Settings → Salary slip layout. Drag the parts in the order you want (or ↑ ↓), show or hide them, choose the top's parts, the logo's place and size, the brand colour and the title in both languages; a sample slip changes as you go. Preview, save, undo.
- The Excel copy follows: its CAPYCOURSE SLIP gets the same order, hidden parts hidden below the printed area, your logo in its place and size, the brand colour, and the titles from Setup AC19 / AC20 (tagline AC21, contact line AC22). Your choices in H3, H4 and H7 stay where they are.

## 0.5 · 27 Nov 2026 · Tutors' pay and the salary slip
- Tutors' pay: each tutor's salary per month, worked out with the same rules as your Excel (only Present lessons count; bonuses and corrections included), with what was paid and what is still to pay. Tap a tutor for the details: one line per student, every lesson that counts, the salary payments.
- Your Excel's pay records of 2026 are in the app: every lesson, bonus and correction of the tutor areas and the salary payments. The import checks the app's salary per tutor per month against your Excel's own summary; for your file: the same for every month.
- Add a bonus, a correction (+ or − sessions, or an amount, with the reason) or a salary payment, with preview and undo. A new salary payment starts with what is still to pay written in the box.
- The salary slip, like the Excel slip, in English or Indonesian: switch on the slip page, then print or save it as a PDF (the account number is printed in full, on screen it stays behind dots).
- The Excel slip has a language choice too: CAPYCOURSE SLIP, cell H7 (Bahasa Indonesia / English). Setup AC18 holds the English slip footer.
- The updated Excel copy now also gets the bonuses, corrections and salary payments you add in the app, each only once.
- Tutors see "My pay": their own months and slips, without your accounts or notes. Home shows them their pay this month; your Home shows tutors' salary still to pay.
- Who sees what is stricter: tutors see their own fee per session but no longer the student's price, admin fee, e-mail, address, birth date or notes, nor which account a lesson was paid into.

## 0.4 · 27 Nov 2026 · Payment accounts, clearer forms, practice data
- Settings is one page in three parts: School details, Payment settings and Payment accounts, each with its own Edit button. No more double "Change settings" buttons.
- Accept or reject a payment by mistake? Tap Undo in the green message right away.
- Settings show what they really are: the e-mail for payment proofs is written in its box (it starts as your own e-mail) instead of "empty = your e-mail". A new weekly time starts with today as its first day.
- Private details (the e-mail for payment proofs, account numbers) show as dots, with an eye button to see them, like a password box.
- On a phone, details are easier to read: each label sits above its value.
- Home is calmer: today's lessons with "Whole week", the payments row and the tiles; the lesson page says "Not paid yet" for a lesson that has already started.
- Payment accounts are now a list (Settings → Payment accounts): add an account with its bank, account number, account holder and currency, edit it, remove it (it is kept for past payments and can be restored) or undo. Your 3 Capycourse accounts from the Excel are already there; only the bank and number are left to fill in.
- Students see each account on the Pay page as a card with the number in large type and a "Copy number" button.
- The updated Excel copy has the same account list (Setup, columns AV to AZ), so numbers typed in the Excel come back into the app too.
- Clearer forms everywhere: every field shows an example of what to type, optional fields say so, yes / no choices are switches, and small choices (currency, class type, status, length, day, time zone, attendance, sessions) are buttons you tap.
- Home: a payments row you can tap (proofs to check, coming lessons not paid, no shows, paid this month) and quick access tiles to every section. Add buttons show a +.
- Practice data for testing: made-up tutors and students with lessons and payment proofs, marked "Practice". They never go into the Excel copy, and Data → Remove practice data deletes exactly them.

## 0.3 · 26 Nov 2026 · Pay before the lesson, several courses, the updated Excel copy
- Students pay before the lesson: on the new Pay page they tick the lessons, see the amount and how to pay, and send a photo of the transfer.
- You get an e-mail for every new payment proof (free, through your own Gmail; set it up once, see the user guide).
- Payments page: check each proof with its photo, accept it (choose the account it was paid into) or reject it with a reason the student sees. A mistake can be put back.
- A lesson still not paid when it starts shows "No show · not paid" to the student and the tutor. When this happens is a setting (at the start, hours before, or off). You can mark any lesson paid or not paid by hand, for example when the proof came by WhatsApp.
- One student, one sign-in, several courses: for example English with one tutor and Mandarin with another. Switch a course to another tutor, or put a substitute tutor on a single lesson.
- Download updated Excel: a copy of your CapyCourse workbook with everything from the app written into its typed columns, including the reported lessons with paid into and Received ✓. Your own workbook is never changed; dropdowns and formulas stay; every copy is checked first.
- Your CapyCourse data is in the app: 18 tutors, 163 students with 217 courses, the course rates and settings.
- The payment accounts and "How to pay" come from your Excel file; saving Settings with an empty field works again.

## 0.2 · 26 Nov 2026 · Schedule and lessons
- Give each student weekly times (day, time, length, time zone): the lessons appear by themselves, 4 weeks ahead.
- Schedule: the whole week at a glance, today marked, with each lesson's state. The admin tutor can show one tutor.
- Move or cancel a lesson, or add an extra one. A moved lesson stays moved.
- Tutors report each lesson: attendance (present, absent, excused), sessions (1, or 2 for a 2-hour lesson), topic, notes and homework. "To report" lists what is still open.
- Each lesson shows the tutor's pay for it, with the CapyCourse rules (only Present lessons count).
- Students (or parents) see their coming lessons and tap "I'll be there" or "I can't come"; the admin tutor sees who can't come on Home.
- Home shows today's lessons and how many are still to report.
- A student on break or stopped gets no new lessons.

## 0.1 · 25 Nov 2026 · First preview: people, courses and prices
- Sign in as the admin tutor, a tutor or a student (a parent uses the student's sign-in).
- Tutors: add and edit them, with their courses, bank details and whether they are admin fee free.
- Students: add and edit them, with their tutor, subject, class type, own price or admin fee, and status (active, on break, stopped). Search and filter the list, and download it for Excel.
- Course rates: the price and admin fee per subject and class type, taken from the CapyCourse Excel file. The tutor's fee per session is worked out by itself, with the same rules as the Excel file.
- Every change shows a preview (before and after) first, and the last change can be undone.
- Import tutors, students, course rates and settings from a copy of the CapyCourse Excel file.
- Download a backup, restore a backup, and go back to a safety copy made before every import.
- Choose English or Indonesian, rupiah or NT dollars (the other currency shows small next to every amount, at today's rate), Indonesia time (GMT+7) or Taiwan time (GMT+8), and a light or dark screen.
- Works on a phone and a PC.
