# Milestone 4: tutors' pay and the salary slip (study and questions)

**Date:** 27 Nov 2026 · Read only: your CapyCourse workbook copy (`excel/source/`) and the CapyCourse part of
Financial Plan Automation. Nothing was changed. Only counts are written here, no names or amounts.

## 1. What I found

**How your Excel does tutors' pay today**

- **Teacher's pay of a lesson** = sessions × (price − admin fee), with the same price / admin fee rules the app
  already uses. Only **Present** lessons count (your answer in milestone 2).
- **Bonus**: a row of kind Bonus in the tutor's lesson area, no student, the amount typed as the teacher's pay.
- **Correction**: a row of kind Correction that fixes a mistake (+ or − sessions, or an amount), with a note.
- **Salary payments** (RECORDS U:Z): teacher · month · paid on · amount · paid from · note. Worked out
  automatically: the salary of that month, paid for it, **still to pay**.
- **Salary slip** (CAPYCOURSE SLIP, A4, one page, in Indonesian): "SLIP GAJI TUTOR", school name, "REKAP FEE KURSUS
  <courses>", slip number **CC-<year>-<month>-<TUTOR>**, Nama Tutor, Periode (1–30 November 2026), Kursus,
  **Status Pembayaran** (Belum dibayar / Dibayar Rp x dari Rp y / LUNAS + date), one line per student
  (No · Nama Kelas · Jumlah Sesi · Fee per Sesi · Total Fee, "(NTD)" for a student paying into the NTD account),
  the bonuses, Total Sesi, Total Pendapatan (Rp) and (NTD), the tutor's bank details, "Hormat kami", signed by,
  school name, the slip footer.

**What is in your Excel now (this year, 2026)**

- 16 tutor areas with **2,635 rows**: 2,611 lessons, 19 corrections, 5 bonuses, January to November (November: 168
  rows so far). All of them were entered in the Excel (none by the app yet).
- **72 salary payments**, January to October. November is not paid yet.
- The app has none of these yet: it only has its own lessons since 26 Nov 2026, and the reported ones are practice
  data.

## 2. The proposal

**A new "Tutors' pay" section** (admin tutor), one page per month:

- Every tutor of that month: sessions, teacher's pay from the lessons, bonuses, corrections, **salary**, paid,
  **still to pay**, and a status chip (Not paid / Partly paid / Paid). A total row at the bottom.
- Tap a tutor → **the tutor's month**: per student the sessions, fee per session and total (like the slip), each
  lesson that counted, the bonuses and corrections, the salary payments, and the buttons **+ Bonus**,
  **+ Correction**, **+ Salary payment** and **Salary slip**.
- **+ Salary payment**: tutor and month are filled in, the amount box holds the still-to-pay amount (written in the
  box, you can change it), paid on = today, paid from = one of your accounts, note. Preview → save → undo, like
  everything else.
- **+ Bonus** (date, amount, note) and **+ Correction** (date, student or none, + / − sessions or an amount, a
  reason): only the admin tutor. Preview → save → undo.
- **Salary slip**: the same page as your Excel slip (same layout, labels, slip number and status), shown in the
  browser on one A4 page, with **Print / save as PDF**. Works on the phone too.
- **Home**: a "Still to pay" tile (how many tutors and how much, for past months).
- **Excel copy**: bonuses and corrections go into the tutor's area (kind Bonus / Correction, "App #number" in the
  note), salary payments into RECORDS U:Z (Entered by "App · admin"). The check covers them. A salary payment for a
  month of another year than the Excel's year is not written (the Excel only has Jan–Dec of one year); the check
  lists it.
- **Rows already in the Excel** (question 1): kept as they are. A mistake in them is fixed the Excel way, with a
  Correction, never by changing the old row. That way the old rows never need to be written back.
- Words used: teacher's pay, bonus, correction, salary, salary payment, still to pay, salary slip (your Excel's
  words).

## 3. Questions

**Q1. The pay records already in your Excel (2026 lessons, bonuses, corrections, 72 salary payments)?**

- **a (recommended)**: the app reads them from the Excel copy with the import you already use (typed columns only),
  marked "from Excel", and never writes them back (they are already there). The app's months then match your Excel
  from January, and the November slip and still to pay are complete. The import is checked: the app's salary per
  tutor per month must equal your Excel's own summary, or it says where it differs. A new import (e.g. after the
  WhatsApp bot added lessons) adds only the new rows.
- **b**: the app's pay starts at 1 December 2026; earlier months stay in the Excel only. (November would be
  incomplete in the app.)

**Answer:**a)

**Q2. Who sees the pay?**

- **a (recommended)**: you see every tutor; each tutor sees only their own months, slips and salary payments
  ("My pay"); students never see it.
- **b**: only you.

**Answer:**a), The web view for each admin tutor (owner), employee tutor and students must be different. Every user (expect owner / admin tutor)has their limitation to what they can see (adjusted correctly by their role)

**Q3. The language of the salary slip?**

- **a (recommended)**: always Indonesian, exactly like your Excel slip, so tutors get the same document as before.
- **b**: the language of the person reading it (English or Indonesian).

**Answer:**I prefer b) make it interchangeable between language directly on the salary slip page. Remember the rules that change should also be implemented to excel file, so I expect you can add a language change feature to excel file also. (Since I'm using Excel 365, i believe it has the latest formula update and translate is available)

## My review of your answers

- **Q1a:** done. Your Excel's 2026 pay rows (2,635) and salary payments (74) are in the app; the app's salary per
  tutor per month equals your Excel's summary in every month. One rule came along from the Excel: "still to pay"
  counts from the start month (Setup AC7, now 1 Nov 2026), so January–October show their salary but nothing as
  still to pay, exactly like the Excel's "Still to pay (from the start month)".
- **Q2a + your note:** done, and stricter than before: a tutor sees their own pay, slips and fee per session, but no
  longer the student's price, admin fee, e-mail, address, birth date or notes, nor your accounts and notes on salary
  payments. A student sees no pay at all. The user guide has a "Who sees what" table (part 25).
- **Q3b + Excel:** done. The slip page has an English / Bahasa Indonesia switch. In the Excel copy, CAPYCOURSE SLIP
  has a language dropdown in **H7**; every printed text follows it. I used plain IF formulas instead of Excel's
  TRANSLATE: TRANSLATE is a machine translation through an online Microsoft service, so the words could differ from
  the app's slip ("LUNAS" might not become "PAID") and it needs internet. With IF formulas both slips use exactly the
  same words, offline. The English footer is a new setting (Settings → School details; Excel Setup AC18).

## 4. After your answers

I build it as milestone 4 (version 0.5): the user guide (English and Indonesian), the version log, tests with
made-up data, the Excel copy and its check (`update_excel.bat` must say CHECK OK), screenshots (PC / phone,
light / dark), and I stop for your review. Nothing is committed or pushed.
