# Where the app's data and photos go when it goes online, explained

**Date:** 27 Nov 2026 · **Nothing to do now.** You put going online on hold (Q1 and Q2 in
`docs/archive/GOING_LIVE_STUDY.md`). This page is the plan for that day, so nothing has to be decided again.

---

## 1. Today, on this PC

| What | Where on this PC | Uploaded to GitHub? |
|---|---|---|
| All data (tutors, students, lessons, payments, pay, settings, logo) | `data/capy.sqlite3` (one file) | Never |
| Payment proof photos | `data/uploads/` | Never |
| Your Excel workbook and the updated copy | `excel/source/`, `excel/exports/` | Never |
| Safety copies (checkpoints) | inside the database file | Never |
| Gmail app password | `.env` | Never |

**Make a spare copy now and then:** Data → *Download backup* (one small file, about 1–2 MB). Keep it on a USB drive
or in your own cloud folder. It holds everything except the photos.

## 2. The day it goes online: three homes, all free

| What | Goes to | Free limit | Why there |
|---|---|---|---|
| All data | **Neon** (a Postgres database), added from inside Vercel, region Singapore | 1 GB | The app already works with it; your data today is about 1–2 MB, so years of room |
| Payment proof photos | **Vercel Blob, a private store** (region Singapore) | 1 GB, 2,000 uploads a month | Photos would fill the database; private: a photo opens only through the app, for you and the student who sent it |
| The Excel copy | stays on **this PC**: `update_excel.bat` reads the online database (it only reads) | — | Your workbook (4.4 MB) is too close to the 4.5 MB upload limit (Q3 a) |

**How long photos are kept online:** about 800 photos a month at about 120 KB is about 100 MB a month. To stay
within 1 GB, photos are deleted automatically **3 months** after you accept or reject them (6 months if you prefer:
the self-check warns at 80 %). The payment itself (amount, lessons, date, who checked it) stays forever. Photos
that matter longer can be downloaded before then.

**Moving the data:** on this PC Data → *Download backup*; online, after creating your admin account with your
SETUP_CODE, Data → *Restore backup* → the file. The photos on this PC are not moved (the real ones start online).

## 3. Who can see what online

- The database and the photo store belong to **your** Vercel account, region Singapore. Nobody else has access.
  Vercel and Neon hold the data for you; neither uses it.
- Photos are **private**: no public link exists. The app fetches a photo only for you and the student who sent it.
- The daily self-check watches the database and the photo store and warns you (red card + e-mail) at 80 %.

## 4. Before going online, decide

1. Q1: Vercel's free plan is only for non-commercial use (you said you will make sure it is not commercial).
2. How long photos are kept online: 3 months (recommended) or 6 months.
3. Connect GitHub (the browser sign-in, `docs/GITHUB_SIGNIN_EXPLAINED.md`): Vercel takes the app from there.

Then I write the click-by-click steps and do the rest with you.

## 5. The two Vercel files to make again on that day

They were removed on 28 Nov 2026 (owner: no hosting for now). Put them back in the main folder, exactly like this:

`vercel.json` (Flask, region Singapore, the daily self-check at 06:00 Indonesia time = 23:00 UTC):

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "flask",
  "regions": ["sin1"],
  "crons": [{ "path": "/cron/self-check", "schedule": "0 23 * * *" }]
}
```

`.vercelignore` (only the app goes online):

```
# Only the app goes online: never the owner's materials, local data, tools or tests.
materials/
data/
.tools/
.venv/
tests/
scripts/
docs/
*.bat
*.ps1
```
