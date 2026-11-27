# Brief questions

**Date:** 25 Nov 2026
**Purpose:** collect the answers needed to write the one-page brief (`docs/BRIEF.md`, guideline chapter 5).

---

## 1. What was found

- The project folder was empty. Nothing in it breaks a guideline rule.
- The start message did not include the project idea (the placeholder text was still there). The only clue is the
  folder name: **"Tutor and Student Course Management System"**.
- So nothing is assumed yet. The questions below fill in the brief.

**Update 25 Nov 2026:** the idea is now known: a tutor and student course management system with the same kind of
features as **damping.asia**. The reference is studied first in `docs/studies/REFERENCE_STUDY.md`. The feature list from
that study **replaces Q7** below. The other questions still count, and you can answer them at any time.

## 2. The proposal

Answer the questions below. Then I write `docs/BRIEF.md` (one page) from your answers, and you approve it.
Nothing gets built before that.

**How to answer:** write the letter (or your own words) on the **Answer:** line under each question. You can also
just answer in the chat; I copy the answers into this file.

---

## 3. Questions

### Q1. Who is the app for?

- **a)** One tutor (you) who manages your own students and courses. *(recommended: smallest start, can grow later)*
- **b)** A small tutoring centre with several tutors and one person in charge.
- **c)** An open site where students find and book tutors (a marketplace). Much bigger job.

**Answer:**It is start by me the admin tutor, who has all the access. But I want the other employee tutor to also has an access to manage their teaching schedule and confirm the student attendance (other feature see the damping.asia for reference). Student can also login to confirm their schedule to tutor and submit their payment proof (other feature see the damping.asia for reference))

### Q2. Who logs in to the app?

- **a)** Only the tutor(s). Students don't use the app themselves.
- **b)** Tutors and students. Students see their own schedule, materials and results. *(recommended)*
- **c)** Tutors, students and parents.

**Answer:** Admin Tutor (owner), Tutor (Employee), and student/parents (no need to separate student and parents in this project)

### Q3. On which devices?

- **a)** Phone and PC, in the web browser (no app store). *(recommended: free, one version for all devices)*
- **b)** PC only.
- **c)** A real phone app from the app stores. Note: this costs money (store fees), so it breaks the "nothing may
  cost money" rule unless you decide otherwise.

**Answer:**a. Phone and PC (browser) no need for an app for now

### Q4. Where does it run?

- **a)** Online, on a free cloud host, so students can reach it from their own phones. *(recommended if your answer
  to Q2 is b or c)*
- **b)** Only on your own PC, for you alone. (Your PC never serves the app to other people.)

If **a**: I check the free limits of a few hosts first and then ask you which one you want.

**Answer:**Online from vercel.

### Q5. Roughly how many people?

- **a)** Up to 10 tutors and 100 students.
- **b)** Up to 50 tutors and 1,000 students.
- **c)** More than that.

This decides which free limits are enough.

**Answer:** Up to 20 tutors and 500 students (currently have 10 tutors and 200 students, need to expand later)

### Q6. Are any of the students children (under 18)?

- **a)** Yes, some or all.
- **b)** No, adults only.

This matters for privacy: data about children needs extra care (for example, contact through a parent).

**Answer:**Yes some kids,but most of it adult

### Q7. Which features? Mark each one: **M** = must-have, **N** = nice-to-have, **O** = out of scope

| # | Feature | M / N / O |
|---|---|---|
| 7.1 | List of students (name, contact details) | |
| 7.2 | List of courses (subject, level, price) | |
| 7.3 | Enrol a student in a course | |
| 7.4 | Lesson schedule / calendar | |
| 7.5 | Attendance (who came to which lesson) | |
| 7.6 | Homework and course materials (files to download) | |
| 7.7 | Grades or progress notes per student | |
| 7.8 | Fees: what each student owes and has paid (record only, no online payment) | |
| 7.9 | Online payment by card or transfer inside the app (note: payment services usually take a fee) | |
| 7.10 | Reminders to students (lesson tomorrow, fee due) | |
| 7.11 | Reports and export to Excel | |
| 7.12 | Other: | |

**Answer:** (fill in the table above) 
I follow your recommendation for the starter, I will evaluate later

### Q8. Language, money and time

- **Q8.1** Language of the app: **a)** English **b)** another language (which?) **c)** two languages (which?)
- **Q8.2** Currency for fees (if 7.8 is M or N): ________
- **Q8.3** Your time zone (for lesson times): ________

**Answer:**1.English and Indonesian; 2.IDR and NTD (convertable and can be selectable); 3. GMT +7 and GMT+8 Indonesian and Taiwan time, can be selectable 
### Q9. What do you already have?

- **a)** Nothing yet; we start fresh.
- **b)** Existing lists (spreadsheet, paper, another app) that should be brought in. Please say where they are; I
  only open the files you name.

**Answer:**a) nothing start fresh

### Q10. When is it "done"?

In one to three sentences, what must you be able to do for the first version to count as finished?
Example: *"I can add a student, put them in a course, and see this week's lessons on my phone."*

**Answer:**Make your plan, split it into several session then let's see

---

## 4. My review of your answers (25 Nov 2026)

**What I understood**

| # | Your answer |
|---|---|
| Q1 | Three kinds of users. **Admin tutor** (you, the owner) can do everything. **Tutors** (employees) manage their own teaching schedule and confirm attendance. **Students** confirm their schedule and send their payment proof. More features as on the reference site. |
| Q2 | Logins: admin tutor, tutor, student. A parent uses the student's login (no separate parent account). |
| Q3 | Phone and PC, in the browser. No app-store app. |
| Q4 | Online, on **Vercel**. |
| Q5 | Up to **20 tutors and 500 students** (now about 10 and 200). |
| Q6 | Some students are children, most are adults. |
| Q7 | You follow my recommendation to start; I propose must-haves in the brief, from the reference study. |
| Q8 | **English and Indonesian** (the user picks). **IDR and NTD** (pick one, amounts can be converted). **Time zones GMT+7 (Indonesia) and GMT+8 (Taiwan)** (pick one). |
| Q9 | Start fresh, no lists to bring in. |
| Q10 | I propose the "done" criteria per milestone, split over several sessions. |

**Explanations and notes**

- **Children (Q6):** because some students are children, the app keeps only what it needs (name, contact, course,
  payments) and student pages are visible only to that student, their tutor and you.
- **Payment proof (Q1):** students upload a photo of their transfer. Those photos need file storage on the host.
  Before building it, I check the free limits of the storage (rule 3).
- **Time zones (Q8):** every lesson time is stored once, in one fixed way, and shown in the zone the user picks. A
  lesson at 19:00 in Jakarta then shows as 20:00 in Taipei, never two different records.
- **Q9 vs your CapyCourse Excel:** "start fresh" means no lists to bring in **now**. But see Q11 below.

### Q11. Lessons and money are already recorded in the CapyCourse Excel. Which one is the master?

If both the Excel file and this app record the same lessons, every lesson gets typed twice (rule 13: one source for
each thing).

- **a)** For now this app runs **on its own**, with its own data. Joining it with the Excel file and the control
  panel is a **later milestone**, planned separately so the Excel file is never put at risk. *(recommended)*
- **b)** This app becomes the master for lessons from day one, and later sends them into the Excel file.
- **c)** The Excel file stays the master; this app only shows the schedule and attendance, no money.

**Answer:**for now a), later we can decide how to mitigate the duplicate record. We can make the double input / duplicate data detector and notice me as the owner to remove that duplicate and only keep real one. Or you can detect it before it even inputted, means it won't have this issue from the start because it will be prevented before it even happens.  

### Q12. Converting IDR and NTD: where does the exchange rate come from?

- **a)** You type the rate (for example once a month) in the settings. Free, and always the rate you actually used.
  *(recommended)*
- **b)** A free online rate service, updated daily. Free limits to be checked first; the rate may differ from your
  bank's.

**Answer:** Basically it should be simple and free, just like excel formula. You can use google rate or anything. This should not be a problem and it is supposed to be always free. I don't need to type the currency by myself. And when I type one of those currency, the other currency should also shows in the bottom right of the text field box (where you key in / enter the value), with a smaller font. I'm not sure how to explain without a visual but I'm sure you get it
