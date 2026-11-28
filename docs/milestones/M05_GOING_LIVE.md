# Milestone 5: ready for real use (version 0.7), going online on hold

**Built:** 27 Nov 2026 · **Status:** the local part is done (owner approved 0.7 on 27 Nov 2026).
Going online (Vercel, Neon, photo store) and GitHub are on hold (owner, 27 Nov 2026). Version **1.0** is kept for
the day the app is online and in real use.
Questions and answers: `docs/archive/GOING_LIVE_STUDY.md` (Q1 a + hold, Q2 hold + a storage guide, Q3 a, Q4 a, Q5 a,
Q6 a; the token skipped for now).

## What was built

- **Sign-in device limit** (`capy/auth.py`): 20 failed sign-ins per device (internet address) in 15 minutes → that
  device waits; kept one day at most (table `login_failures`). The account lock (5 wrong passwords) stays.
- **Phone's home screen** (`capy/live.py`): `/manifest.webmanifest` (name, colour, icons from the brand logo or the
  first letter: `/brand/icon-<size>.png`), `/sw.js` (only the offline page is kept), `/offline`; Profile →
  Install on your phone (steps + an Install button where the browser offers it).
- **Daily self-check** (`capy/selfcheck.py`): database answers, exchange rate ≤ 3 days old, lessons made ≥ 7 days
  ahead, database and photos below 80 % of the free 1 GB; result in settings; red card on the admin Home; one
  e-mail per new problem (Gmail, to Settings → E-mail for payment proofs). Runs: on this PC at the first Home of
  the day; online by Vercel's daily timer `/cron/self-check` (06:00 WIB, `vercel.json`, needs `CRON_SECRET`);
  Settings → Self-check → Check now. `/health` for a host or a watcher (no personal data).
- **Invitations** (`/invite/<person>`): a ready message in English or Indonesian (address, code, password, install),
  WhatsApp link (an Indonesian 08… number becomes 62…), Copy; Settings → Brand → App address (checked: https://).
- **`release.bat`**: saves the version on this PC; uploads only once GitHub is connected.
- **`docs/ONLINE_STORAGE_EXPLAINED.md`**: where data, photos and the Excel copy go on the day it goes online.
- `vercel.json`: region Singapore (`sin1`), the daily timer (used once online). Removed on 28 Nov 2026 (no hosting
  for now); its exact content is in `docs/ONLINE_STORAGE_EXPLAINED.md` part 5.

## How to check it (acceptance checklist)

- [ ] Home: no red card (all OK); Settings → Self-check → Check now says all OK.
- [ ] A student's or tutor's page → Invite (WhatsApp message) → switch the language → Copy the message.
- [ ] Profile → Install on your phone: the steps are there; in Edge on this PC the install icon appears in the address bar.
- [ ] Sign out, try a wrong password a few times: the account waits after 5.

## What was checked

- 81 automatic tests pass (5 new: the device limit, health and the daily timer, the red card and one e-mail per
  problem, the home-screen files, the invitation with code and WhatsApp link).
- The self-check on the owner's data (dry run, no e-mail): all OK.
- `update_excel.bat`: CHECK OK (nothing new goes into the Excel: these are app-only features).
- Screenshots PC / phone, light / dark, including the invitation, the red card and the install card.

## Not done yet (on hold, owner's choice)

GitHub upload (token), Vercel, Neon, the private photo store, moving the data online, the app address, version 1.0.
