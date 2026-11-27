# CapyCourse Excel: which cells are typed, which are automatic

**Date:** 25 Nov 2026 · **Read only** from `D:\Claude Project\Financial Plan Automation` (CapyCourse part:
`bot/course.py`, `scripts/m17/m17_graph.py`, `docs/milestones/17-capycourse.md`). Nothing there was changed.
No names or amounts are copied here.

## 1. What was found

The Excel file has **four CapyCourse sheets**. In every sheet, a **blue header = you type**, a **dark grey header =
automatic** (a formula; typing there breaks it). Yellow cells in Settings are typed settings.

### CAPYCOURSE SETUP

| Part | Typed (you) | Automatic (formula) |
|---|---|---|
| **Teachers** A:N (rows 6–55) | A teacher (short name, unique) · B name on the slip · D active · E admin fee free · F bank · G account number · H account holder · I started on · J note | C courses (from Teacher courses) · K active students · L sessions this year · M salary this year · N last month taught |
| **Teacher courses** AQ:AR | teacher · course (one row per pair) | AT the list of every course |
| **Students** P:Z (rows 6–505) | P student · Q teacher (the tag) · R class type · S price per session · T admin fee per session (0 = none) · U active · V subject (blank = the teacher's) · W note | X teacher's fee per session (= S − T) · Y sessions this year · Z payments this year |
| **Course rates** AK:AO | subject · class type · price per session · admin fee (blank = the default) | AO teacher's fee per session |
| **Settings** AB:AD | AC6 default admin fee (5,000) · AC7 start date · AC8 school name · AC9 slip footer · AC10 signed by · AC17 the NTD account | AC11 year · AC12–15 rows used · AC16 **rate: 1 NTD in Rp** (from BANK ACCOUNT, always current) |
| **Lists** AF:AI | kinds of record · months | the Capycourse accounts · student names |

### CAPYCOURSE LESSONS (one area per teacher, 30 areas side by side)

| Typed | Automatic |
|---|---|
| row 1: the teacher (once) · per lesson: **date · student · kind** (Lesson / Bonus / Correction) · **sessions** (blank = 1) · **price** (blank = usual) · **teacher's pay** (only when different) · **paid into** (account) · **note** · **Received ✓** · **Received on** | rows used · month buttons · **teacher's pay** · **check** (red when wrong) · **Entered by** (Manual / Bot) |

### CAPYCOURSE RECORDS

| Part | Typed | Automatic |
|---|---|---|
| Records A:S | nothing (since 22 Nov 2026) | every lesson of every area stacked; month, subject, sessions used, price used, admin fee, student paid, teacher's pay, CapyCourse keeps, check |
| **Salary payments** U:Z | **teacher · month · paid on · amount · paid from · note** | AA month · AB salary of that month · AC paid for it · AD still to pay · AE Entered by |
| Admin fee per account (row 136) | how much stays in the first account (its default formula says "all") | rows 135, 137 |
| Summary AG:BE, History BG:CC | nothing | everything (History values are written by the year change) |

### CAPYCOURSE SLIP

Choose the teacher and the month; everything else is automatic. Nothing else is typed.

### The rules behind the automatic columns

1. **Price per session:** a price typed on the lesson wins; else the student's own price (S); else the course rate
   (subject × class type).
2. **Admin fee per session:** the student's own (T, 0 = none) always wins; else 0 for an admin-free teacher; else
   the course rate's; else the default (5,000).
3. **Teacher's pay** = sessions × (price − admin fee). A **Bonus** has no student and its amount typed as the
   teacher's pay. A **Correction** fixes a mistake (+/− sessions or an amount).
4. **A lesson paid into the NTD account** has its prices in NTD; CapyCourse counts it in rupiah at the current rate.
5. Only **received** lessons (✓) move the bank balances; only records from the **start date** count.

## 2. The proposal: how Capy Course Manager follows it

- **The app only lets people type what Excel lets people type.** Every automatic column above is **worked out by the
  app** with the same rules (one shared piece of code, tested against the rules above), never typed.
- **The same words:** teacher's pay, admin fee, admin fee free, course rate, class type, bonus, correction, salary
  payment, still to pay, received.
- **Later, joining the Excel file** (a separate milestone, your answer Q11a): the app writes **only the typed
  fields** into a teacher's area (like the WhatsApp bot does: date, student, kind, sessions, price, teacher's pay,
  paid into, note, Received), never a grey column, never SETUP's automatic parts or the SLIP. Each lesson gets an id
  so it can never be entered twice.
- **Small differences, on purpose:** the app has a student **status** (Active / On break / Stopped) where Excel has
  Active Yes/No (On break counts as Active in Excel); lesson times and attendance are new (Excel has no timetable).

## 3. Questions

None: I confirm this layout and build the app on it. If something above is wrong, write it here.

**Answer:**
