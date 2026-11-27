# Milestone 5: going live (version 1.0): what I found, my plan, your questions

**Date:** 27 Nov 2026 · **Status:** waiting for your answers. Nothing is built or uploaded yet.

Please write your choice on each **Answer:** line (for example `a`), add a note if you like, save the file and
tell me in the chat.

---

## 1. What I found

**Online nothing exists yet.** No GitHub copy, no Vercel project, no online database. The app runs only on this
PC. That is what you decided on 26 Nov ("build on the PC first, upload at the end").

**What is already prepared:**
- The app can run on Vercel: the start file and `vercel.json` are there.
- It works with the online database type (Postgres) as well as with the file on this PC.
- The first admin can only be created online with a code you set yourself (SETUP_CODE).
- Pages send the usual safety headers, and the login cookie is secure online.

**Moving your data online is easy.** A full backup of your data (tutors, students, courses, the 2026 pay, logo,
layout, settings) is **1.2 MB**. That is well under Vercel's 4.5 MB upload limit, so the Data page's backup →
restore can carry it online in one go.

**Found, must be fixed before going live:**
- **Sign-in attempts are not limited yet.** Online, someone could try passwords without end. I add a limit
  (e.g. 5 wrong tries → wait 15 minutes).
- **Payment photos are kept as files on this PC** (`data/uploads/`). Online there is no lasting disk, so they need
  an online home (question Q2).
- **The Excel copy is made from your workbook on this PC.** Online the app has no copy of it, and your workbook
  (4.4 MB) is right at Vercel's 4.5 MB upload limit (question Q3).
- **8 practice people** (made-up) are still in the app. They are removed before the move (Data → Remove practice
  data).

**Free limits (checked today):**

| Service | For | Free limit | What happens at the limit |
|---|---|---|---|
| Vercel Hobby | the app online | free, **non-commercial use only** | see Q1 |
| Neon (free) | the online database | 1 GB per project, 100 compute hours / month | new data can't be saved until space is freed |
| Vercel Blob (private store) | payment photos | 1 GB, 10 GB transfer, 2,000 uploads / month | the photo store is blocked up to 30 days |
| Vercel Cron (Hobby) | the daily self-check | once a day | — |
| Gmail (your own) | e-mail to you | about 500 e-mails / day | — |

How fast the photo store fills: about 200 students × about 4 proofs a month ≈ 800 photos. At about 120 KB each
(made smaller in the phone first) that is about **100 MB a month**, so 1 GB lasts about 10 months. Keeping
photos for a limited time keeps it free (Q2).

## 2. My plan for milestone 5

1. **Ready for the internet (on this PC first):**
   - limit sign-in attempts;
   - photos into the private online store (Q2);
   - a page `/health` that says whether the app and its database answer (no personal data);
   - tests for all of it.
2. **Install on the phone's home screen:**
   - the app gets a name and icon (your logo), so "Add to Home screen" works on Android and iPhone and opens like
     an app;
   - nothing private is kept on the phone.
3. **Daily self-check (free):**
   - once a day Vercel calls the self-check (is the app up, does the database answer, is today's exchange rate
     there, is the photo store nearly full);
   - a red card on your Home when something is wrong, plus an e-mail if you choose it (Q4).
4. **Version 1.0:**
   - version log, user guide (going live, installing on the phone, the self-check, inviting people);
   - a checkpoint, then the final checks.
5. **Going online, together with you.** You do the account steps (I write them click by click); I do the rest:
   - GitHub (private copy of the code);
   - Vercel (the app, region Singapore, closest to Indonesia and Taiwan);
   - Neon (the database) and the private photo store, both added from inside Vercel;
   - the settings (SETUP_CODE, Gmail);
   - you create your admin account online; we move your data (backup → restore);
   - I check the live app shows version 1.0 and works on your phone.
6. **Inviting tutors and students** (Q5), once you have tested it yourself.

## 3. Questions

### Q1. Vercel's free plan and real use by Capy Course

On 25 Nov you chose Vercel's free Hobby plan "while use is not commercial". Going live means real use by a school
that charges for lessons, and the app handles their payments. Vercel's terms say Hobby is for personal or
non-commercial use only, and that "any method of requesting or processing payment" counts as commercial. Vercel
could ask you to move to the paid plan, or pause the project.

- **a)** Stay on Hobby for now, knowing this risk; revisit if Vercel asks. Free. (Your earlier decision.)
- **b)** Vercel Pro: about US$20 a month (check the price on vercel.com/pricing before choosing). Clearly allowed.
- **c)** Before going online, I first study a free host that allows commercial use (other hosts, their limits and
  terms) and report back. Milestone 5's steps 1–4 can be built meanwhile, because they work on any host.

My recommendation: **c**. You want everything free and the rules clear; if no good free host is found, you choose
between a and b with the facts.

**Answer:**a) i will make sure this is not commercial. in the meantime you can hold the vercel deploy for now. just push to git and preview on local.

### Q2. Where payment photos live online, and for how long

- **a)** Vercel Blob, a **private** store (photos can be opened only through the app, by you and the student who
  sent them). Photos are deleted automatically **3 months** after you accept or reject them; the payment itself
  (amount, lessons, date, who checked it) stays forever. (recommended)
- **b)** The same, but photos are kept **6 months** (the store fills faster: watch the self-check).
- **c)** Inside the database (Neon), 3 months. One service fewer, but the database's 1 GB is shared with all your
  data.

**Answer:**hold vercel deployment, make a guideline for this where to save the data later.

### Q3. The updated Excel copy once the app is online

- **a)** `update_excel.bat` on this PC reads the **online** database (it only reads, it never writes) and makes the
  copy here in `excel/exports/` with its check, as now. Your workbook stays on your PC. The *Download updated
  Excel* button online then says to use `update_excel.bat`. (recommended)
- **b)** Also online: upload your workbook on the Data page and download the copy there. Your 4.4 MB file is right at
  Vercel's 4.5 MB limit, so it may fail as the workbook grows.

**Answer:**a) i follow your recommendation

### Q4. The daily self-check warns you by

- **a)** a red card on your Home **and** an e-mail through your Gmail. This needs the Gmail app password once (user
  guide part 17; not set up yet). (recommended)
- **b)** only the red card on your Home.

**Answer:**a) i think i set up the app password for this project already

### Q5. Inviting tutors and students

Each person signs in the first time with their own code, then sets a password.

- **a)** An **Invite** button on each tutor and student. It copies a ready message (the app's address, their code,
  how to sign in and install it on the phone, in their language) that you paste into WhatsApp. Free, no message
  service. (recommended)
- **b)** You hand out the codes yourself (they are on each person's page).

**Answer:**a) this works fine

### Q6. Uploading the code to GitHub

You said no commits or uploads until the build is done. Going live needs the code on your private GitHub, because
Vercel takes it from there. Never uploaded:
- your data;
- the Excel files;
- the `materials` folder;
- `.env`.

The privacy check stops the upload if a private detail or password is found.

- **a)** Yes: at the end of milestone 5, after the final checks, I make the first commit and upload. From then on,
  every release goes through `release.bat`. (recommended)
- **b)** Not yet: I build steps 1–4 on the PC and wait for your go.

**Answer:**a) yes after all the build is done let’s start we can push and commit to github

---

## 4. What you will need to do (after your answers; I write each step click by click)

1. A GitHub account (free) and signing in once with `github_signin.bat`.
2. A Vercel account (free), with two-step login, then importing the project (a few clicks).
3. Inside Vercel: adding the Neon database and the private photo store (a few clicks each).
4. Typing two settings in Vercel: your SETUP_CODE (a code you make up), and the Gmail app password if Q4 a.
5. On your phone: opening the address, signing in, *Add to Home screen*.

Sources for the limits:
- [Neon: 1 GB per project](https://neon.com/docs/changelog/2026-10-02)
- [Neon free plan FAQ](https://neon.com/faqs/managed-postgres-databases-free-tier)
- [Vercel Blob: private storage, Hobby limits](https://vercel.com/kb/guide/python-and-vercel-blob)
- [Vercel Blob store limit](https://vercel.com/changelog/increased-blob-store-limit-for-hobby-users)
- [Vercel terms (Hobby: personal or non-commercial use)](https://vercel.com/legal/terms)
- [Vercel community: commercial use](https://community.vercel.com/t/fair-use-of-the-hobby-plan/2725)

---

## My review of your answers (27 Nov 2026)

- **Q1 a + hold:** you keep the use non-commercial; **Vercel is on hold**. The code goes to your private GitHub, and
  you preview the app on this PC (`start.bat`). Milestone 5 is now: GitHub, plus the parts that work on any host
  (sign-in limit, home-screen install, self-check, Invite button), all tried on this PC.
- **Q2 hold:** no online photo store yet. I write a short guide on where photos and data should go when you
  decide to go online (`docs/ONLINE_STORAGE_EXPLAINED.md`). On this PC they stay in `data/uploads/`.
- **Q3 a:** `update_excel.bat` stays the way to make the Excel copy; once online it reads the online database.
- **Q4 a:** red card + e-mail. Your Gmail app password is already in `.env` on this PC (checked: both lines are
  filled in; I did not read them).
- **Q5 a:** an Invite button with a ready WhatsApp message per person.
- **Q6 a:** version 0.6 is saved as a commit (tag `v0.6`); you connect GitHub now (`github_signin.bat`), which
  uploads it. Later versions go up with `release.bat`.
