# Brief: Capy Course Manager

**Status:** APPROVED by the owner · 25 Nov 2026 (later decisions: real data in the app, Vercel free plan, see
`docs/DECISIONS.md`)
**Sources:** answers in `docs/archive/BRIEF_STUDY.md` and `docs/studies/REFERENCE_STUDY.md`

| Question | Answer |
|---|---|
| **Goal: what problem, for whom?** | Capy Course (English and Mandarin lessons) runs its tutors, students, lesson schedule, attendance, invoices, payment proofs and tutors' salaries in one web app, instead of chats and spreadsheets. Same kind of features as the reference site damping.asia, with our own name, look and texts. |
| **Users** | **Admin tutor** (the owner): everything. **Tutors** (employees, now about 10, up to 20): their own schedule, students, lesson reports and attendance. **Students / parents** (one login per student; now about 200, up to 500): confirm coming lessons, see invoices, upload payment proof. |
| **Devices** | Phone and PC, in the web browser. Can be added to the phone's home screen. No app-store app. |
| **Languages, money, time** | English and Indonesian (each user picks). Amounts in IDR or NTD, the other currency shown next to it, with a free daily rate. Time zone GMT+7 or GMT+8 (each user picks). Dates like "25 Nov 2026". |
| **Data: personal? about other people?** | Yes: names, phone numbers, e-mail, address, birth dates of students (**some are children**), parents' names, tutors' bank details, payment photos and amounts. Only what is needed; each person sees only their own part; never in chat, logs, docs or commits. |
| **Must-haves (first version)** | The **M** rows of the feature list in `docs/studies/REFERENCE_STUDY.md` section 5: sign-in for the three roles, dashboard, schedule with student confirmation, students and billing types with the CapyCourse price and admin-fee rules, lesson reports and attendance, invoices, payment proof upload and check, IDR/NTD, time zones, tutor team, payroll with salary slip, student portal. |
| **Nice-to-haves (later milestones)** | The **N** rows: Google sign-in, home-screen install, Google Calendar, PDF reports, new-student sign-up link, reminders and payment policy, expenses, materials and tasks, WhatsApp share links. Later still: link with the CapyCourse Excel file and the control panel, with duplicate prevention. |
| **Out of scope** | The **O** rows: AI tools (cost money), public tutor directory and marketplace, personality tests, certificates, Indonesian school-book lists, paid plans. Paid WhatsApp, SMS or card-payment services. |
| **Where it runs** | Online on **Vercel** (free plan), with a free **Neon** database, built like the control panel (Python, Flask), so the two can be joined later. Free limits of the database, file storage (payment photos) and exchange-rate service are checked **before** each is used. Your PC never serves the app. |
| **When is it done?** | Each milestone has its own checklist. The first version is done when: (1) you can add a tutor and a student, give the student a weekly schedule and see it on your phone; (2) the tutor confirms the attendance and the student confirms the lesson; (3) the student uploads a payment proof and you mark the invoice paid; (4) you get a tutor's monthly salary slip that matches the CapyCourse rules. |

**Not changed by this project:** the CapyCourse Excel file and the Financial Plan Automation project (read only).
