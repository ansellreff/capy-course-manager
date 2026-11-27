# Settings the owner can change

| Setting | Where | What it does | Default |
|---|---|---|---|
| School name | Settings → Brand (Excel Setup AC8) | Shown on the salary slip | Capy Course (or the Excel value after import) |
| Logo | Settings → Brand → Change logo | Top of every page, sign-in page, browser tab, salary slip, Excel slip | the Excel slip's logo (taken in 27 Nov 2026) |
| App name | Settings → Brand | Top of every page, sign-in page, browser tab | Capy Course |
| Tagline / contact line | Settings → Brand (Excel Setup AC21 / AC22) | Sign-in page (tagline) and the top of the slip when shown | empty |
| Main colour | Settings → Brand | Buttons, links, chips; the slip with "brand colour" on | Blue |
| Salary slip layout | Settings → Salary slip layout | Order of the slip's parts, shown / hidden, top parts, logo place (right / left / none) and size, brand colour on the slip | the Excel's order, all shown, logo right, medium, colour off |
| Slip titles | Settings → Salary slip layout (Excel Setup AC19 / AC20) | The slip's title in each language | SLIP GAJI TUTOR / TUTOR SALARY SLIP |
| Default admin fee per session | Settings → School details | Used when neither the student nor the course rate has an admin fee | 5,000 |
| Start date | Settings → School details | From which day records count (as Excel Setup AC7); tutors' pay: still to pay counts from this month | from the Excel after import |
| Salary slip footer / signed by | Settings → School details | Bottom of the salary slip (Indonesian) and who signs it | from the Excel file after import |
| Salary slip footer (English) | Settings → School details | Bottom of the slip in English (Excel Setup AC18) | "Thank you for teaching with Capy Course!" |
| Language of a salary slip | The slip page (English / Bahasa Indonesia); Excel: SLIP H7 | The slip's words | the reader's language; Excel: Bahasa Indonesia |
| Course rates | Course rates | Price and admin fee per subject × class type | the CapyCourse Excel rates |
| Payment accounts | Settings → Payment accounts | The accounts students pay into (bank, number, holder, currency, shown to students); "paid into" choices | from the Excel (Setup AF, AV:AZ) after import |
| Extra payment instructions | Settings → Payments | Text under the accounts on the Pay page | empty |
| 'No show · not paid' from | Settings → Payments | When an unpaid lesson shows "No show · not paid": at the start, N hours before, or off | at the lesson's start |
| E-mail for payment proofs | Settings → Payments | Where the new-proof e-mail goes; required, shown as dots with an eye button | written in the box as the admin tutor's e-mail |
| MAIL_USER, MAIL_APP_PASSWORD | `.env` on this PC (guide part 17) | The Gmail account that sends the e-mail | not set |
| Language, currency, time zone, screen | Profile (per person) | How the app shows itself to that person | English, IDR, GMT+7, automatic |
| SETUP_CODE | Vercel → Settings → Environment Variables | Needed once online to create the admin tutor | none |
| App address | Settings → Brand | The address in invitations (and later the online app) | empty (not online yet) |
| CRON_SECRET | Vercel → Settings → Environment Variables (once online) | Lets Vercel's daily timer run the self-check | none |
| Payment rule, after (days) | Settings → Payment settings (Excel Setup AC23, AC24) | When lessons are still owed: keep teaching / warn / pause lessons, after 3 / 7 / 14 / 30 days | Warn, 7 days |
| Payment reminders | Settings → Payment settings (Excel Setup AC25) | Which reminders are on: 3 days before, on the day, 3 / 7 / 14 days late | all on |
| Healthy hours per week | Settings → School details (Excel Setup AC26) | The weekly load's limit for every tutor (Free slots, notes on a weekly time) | 30 |
| Expense categories | Settings → Expense categories (a list; Excel CAPY EXPENSES column J) | The choices for an expense | Rent, Internet & phone, Teaching materials, Marketing, Transport, Bank fees, Other |
| Teaching hours | Tutor page / the tutor's Profile (Excel Setup BB5:BF105) | When each tutor can teach: free slots come from them | none |
| Opening balance, Balance date | Settings → Payment accounts → Edit (Excel Setup BH:BJ) | Each account's balance from the bank on a date; Finance adds and takes off everything after it | none (from 0 on the start date) |
| Include the practice data | Data → Download updated Excel (a switch, each time) | The practice copy …_practice.xlsx instead of the real copy | off |
