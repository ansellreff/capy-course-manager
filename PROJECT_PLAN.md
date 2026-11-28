# Project plan: Capy Course Manager

**Status (28 Nov 2026):** version 0.14 runs on this PC with the owner's real data. Milestones 1–12 are built (see `docs/milestones/MILESTONES.md`; 10 Learning, 11 bank balances / currency / WORKFLOW and 12 change notes and logs wait for the owner's check). Google (the earlier milestone 11), the sign-up form, going online (Vercel, Neon) and joining the Excel with the control panel are in the backlog. Everything built so far, function by function, and the whole backlog: `docs/PROJECT_SUMMARY.md`. Every build ends with `update_excel.bat` (the updated Excel copy + CHECK OK). GitHub: the owner uploads with `github_signin.bat` when ready (`docs/GITHUB_SIGNIN_EXPLAINED.md`). Brief approved 25 Nov 2026 (`docs/BRIEF.md`).

## Overview

A web app with the same kind of features as damping.asia (studied in `docs/studies/REFERENCE_STUDY.md`), built for Capy
Course with the CapyCourse Excel rules (`docs/studies/CAPYCOURSE_EXCEL_STUDY.md`). Three roles: admin tutor (owner),
tutor, student (one student account, also used by the parents). English / Indonesian, IDR / NTD, GMT+7 / GMT+8. Online on Vercel (free plan) with a Neon
database (free plan); later joined with the Financial Plan Automation control panel.

## Milestones

See `docs/milestones/MILESTONES.md`.

## Rules for this project

- The guideline `CLAUDE-Ansell.md`, plus the special rules in `CLAUDE.md`.
- Real CapyCourse data may be used in the app (owner, 25 Nov 2026), but stays in the app's database (on this PC:
  `data/`; online: the owner's Neon database), never in git, docs, chat or test output.
- The Excel file is only read (import from a downloaded copy); the app never writes into it until the joining
  milestone, and then only the typed fields.

## How to run

- This PC: `start.bat` → http://localhost:5055. Tests: `test.bat`. Excel copy + check: `update_excel.bat`.
- Release: `release.bat "what changed"` (tests, privacy check, commit, push; Vercel deploys from GitHub).
- Screenshots of every page type: `.venv\Scripts\python.exe scripts\take_screenshots.py <folder>`.
