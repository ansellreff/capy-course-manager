# Finance terms: the app, the Excel copy and RECORDS

**Why this note exists (owner, 27 Nov 2026):**

- The sheet **CAPY BILLED MONEY** (0.8–0.10) is now called **CAPY FINANCE**. A copy of an older copy gets it renamed,
  never twice.

- Since version 0.10 the app and the updated Excel copy use **finance terms**.
- Your own CapyCourse sheets (SETUP, LESSONS, RECORDS, SLIP) keep **their own words**. Nothing in them was renamed.
- Later you will move the exported Excel into your main **Financial Management** Excel file (project Financial Plan
  Automation). This note tells you which word means what, and where each number comes from.

## 1. The words

| Earlier word in the app / CAPY BILLED MONEY (0.8–0.10) | Finance term (English) | Indonesian (app) | Where the number comes from (RECORDS / Excel) |
|---|---|---|---|
| Students paid (billed) | **Revenue** | Pendapatan | RECORDS column O "Student paid"; per month row 114 |
| Teachers' pay (bonuses included) | **Tutor fees** | Fee tutor | RECORDS column P "Teacher's pay"; row 115 |
| of which bonuses | of which bonuses | termasuk bonus | RECORDS row 116 |
| CapyCourse kept | **Gross profit** | Laba kotor | RECORDS column Q "CapyCourse keeps"; row 117 |
| Expenses | **Operating expenses** | Biaya operasional | sheet CAPY EXPENSES, column G "Amount IDR" |
| Net income | **Net income** | Laba bersih | gross profit − operating expenses |
| Received | **Cash received** | Kas diterima | RECORDS column T "Received" (the day; ✓ or 0 = counted in the lesson's month) |
| Still owed / Who still owes | **Outstanding** / tab **Receivables** | Belum dibayar / Piutang | RECORDS rows with T empty, from the start date (Setup AC7) |
| Paid in advance | **Prepaid** | Dibayar di muka | the app only (lessons paid, still to come) |
| Salaries paid out | **Salaries paid** | Gaji dibayar | RECORDS salary payments U:Z; row 121 |
| Still to pay | **Salaries payable** | Gaji terutang | RECORDS AD "Still to pay"; row 122 |
| No show · not paid | **Unpaid no-shows** | No-show belum dibayar | the app only |
| Teachers who taught / Students taught | **Active tutors** / **Active students** | Tutor aktif / Siswa aktif | RECORDS rows 119 / 120 |
| Money in / Money out / Net (per account) | **Cash in** / **Salaries paid** | Kas masuk / Gaji dibayar | RECORDS O by H "paid into" and T "received"; salary payments X by Y "paid from" and W "paid on" |
| Left after expenses | **Balance now** = opening balance + cash in − salaries paid − operating expenses, after the balance date | Saldo sekarang | Setup BH:BJ (account, opening balance, balance date) + the above + CAPY EXPENSES |
| — | **Opening balance**, **Balance date** | Saldo awal, Tanggal saldo | typed: the app (Settings → Payment accounts) or Setup BH:BJ |
| How it adds up | tab **Revenue** (By tutor / subject / student / Transactions) | Pendapatan | — |
| Money (menu) | **Finance** | Keuangan | — |

## 2. CAPY FINANCE (was CAPY BILLED MONEY), part by part (since 0.10)

| Part | Old title (0.8–0.10) | New title | Lines / columns | Formulas read |
|---|---|---|---|---|
| 1 | 1 · PER MONTH | 1 · INCOME STATEMENT PER MONTH | Revenue · Tutor fees · of which bonuses · Gross profit · Operating expenses · Net income · *Operating figures:* Sessions · Active tutors · Active students · Salaries paid · Salaries payable · Cash received · Outstanding (B:M = Jan–Dec, N = total) | RECORDS AH114:AS122, RECORDS O / T / J / A / C / D, CAPY EXPENSES G / A |
| 2 | 2 · STUDENTS PAID PER SUBJECT | 2 · REVENUE BY SUBJECT | one row per subject ("—" = no subject) | RECORDS O, K, J |
| 3 | 3 · PER STUDENT | 3 · REVENUE BY STUDENT | Sessions · Revenue · Paid · Outstanding | RECORDS L, O, T, C, A |
| 4 | 4 · MONEY PER ACCOUNT | 4 · ACCOUNT BALANCES | Account · Currency · Opening balance · Balance date · Cash in (RECORDS, after the date) · (app) cash in not in RECORDS yet · Salaries paid · Operating expenses · Balance IDR · Balance (account currency) | Setup BH:BJ and AV:AZ, RECORDS O / H / T / A and X / Y / W (rows 6–1005), CAPY EXPENSES G / E / A, Setup AC7 and AC16 |
| 5 | 5 · WHO STILL OWES | 5 · RECEIVABLES | Student · Lesson · Subject · Tutor · Amount · Age (days) | values from the app on that day |
| 6 | (part 8, per category) | 6 · OPERATING EXPENSES BY CATEGORY | one row per category, total | CAPY EXPENSES G / B / A |
| 7 | 6 · ONLY IN THE APP + 7 · PAYMENT REMINDERS | 7 · FROM THE APP | Prepaid · Unpaid no-shows · payment reminders sent · the payment rule | values from the app on that day |
| — | 8 · EXPENSES AND NET INCOME | moved into part 1 | — | — |

- **Where the rows sit:** row 4 is part 1's title and row 5 its header. Part 1's lines follow from row 6 in the order
  above. The later parts move down with the number of subjects, students and accounts.
- **How to find a line:** look for its label in column A. Each label carries its RECORDS word, e.g. "Revenue IDR
  (RECORDS: Students paid)".

## 3. When moving into the Financial Management file

1. **Copy the sheets:** CAPY FINANCE and CAPY EXPENSES, together with the four CapyCourse sheets. Their formulas
   point at `'CAPYCOURSE RECORDS'!`, `'CAPYCOURSE SETUP'!` and `'CAPY EXPENSES'!`, so the sheet names must stay the
   same.
2. **Settings the formulas read:**
   - Setup AC7 is the start date;
   - Setup AC11 is the year;
   - Setup AC12 is the rows used;
   - Setup AC16 is the NTD rate (from BANK ACCOUNT);
   - Setup AV6:AZ25 holds the payment accounts (with their currency);
   - Setup BH6:BJ25 holds each account's opening balance and its date.
3. **A rule to keep, or to fix in RECORDS:** RECORDS T shows **0** instead of ✓ when Received ✓ is typed without a
   day. CAPY FINANCE counts that 0 as ✓, as checked in Excel on 27 Nov 2026. If RECORDS T is fixed one day to
   show ✓, nothing needs to change.
4. **Words in the Financial Management file:** where it uses its own words, map them with the table in part 1 above.

## 4. The practice copy

Data → *Include the practice data* gives `…_practice.xlsx` with the made-up data in every sheet (titles say PRACTICE
COPY). Never move a practice copy into the Financial Management file: use the real copy (`update_excel.bat`, or the
download without the switch).

## 5. Checked in Excel itself, and the one known difference

- **How it was checked (27 Nov 2026):** the real copy and the practice copy were opened read only in the installed
  Excel and recalculated. Every formula cell of CAPY FINANCE and CAPY EXPENSES gives the app's number (with the same NTD
  rate in Setup AC16), except the one below.
- **The one known difference: a substitute's lesson, in "revenue by subject".** RECORDS takes the subject from the tutor
  whose area holds the row, i.e. the substitute. The app takes the student's own course. The totals are the same; only
  the split by subject differs.
- **Why the export writes some prices:** a substitute's lesson, and an NTD-priced course paid into a rupiah account, get
  their price written in the lesson row (the typed price column), so RECORDS gives the same revenue as the app.
