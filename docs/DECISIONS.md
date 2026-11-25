# Decision log

| Date | Decision | Other options | Why |
|---|---|---|---|
| 25 Nov 2026 | Same kind of features as damping.asia, own name, look and texts | Copy its look | Copying would pass for their app and break copyright |
| 25 Nov 2026 | Python + Flask, Neon Postgres, on Vercel | Node.js / npm, other hosts | Same as the control panel, so the two can be joined later; owner chose Vercel |
| 25 Nov 2026 | **Vercel free (Hobby) plan** while Capy Course use is not commercial; revisit when it grows (owner) | Pro plan (paid), another free host | Hobby is for non-commercial use only; the owner decides to stay on it for now |
| 25 Nov 2026 | The app runs on its own; joining with the Excel file later, with duplicate prevention (owner, Q11a) | App or Excel as master now | No double typing, the Excel file is never at risk |
| 25 Nov 2026 | Exchange rate from a free daily service, fetched once a day and stored (owner, Q12) | Typed by hand | Owner wants it automatic and free |
| 25 Nov 2026 | Real CapyCourse data in the app, no made-up people (owner) | Practice data | Faster review against real life; data stays in the app's own database |
| 25 Nov 2026 | Import reads only the typed (blue) Excel columns, from a downloaded copy | Read through the control panel's Microsoft sign-in | Only the CapyCourse part may be used; the other project's sign-in is outside it |
| 25 Nov 2026 | Dates typed as text ("25 Nov 2026") instead of the browser's date picker | Native date picker | It can show mm/dd/yyyy, which the guideline forbids |
| 25 Nov 2026 | Amounts stored as whole numbers with their currency; computed amounts in rupiah (like Excel) | Decimals | Exact amounts, same as the Excel rules |
| 25 Nov 2026 | Version 0.x until real use starts (1.0 at milestone 5) | 1.0 now | The preview is for review |
