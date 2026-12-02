# Project plan: Capy Course Manager

**Status (2 Dec 2026):** version 0.17 runs on this PC with the owner's real data and keeps the Excel file in the owner's shared OneDrive folder up to date by itself (milestone 14, checked by the owner). Milestones 1–14 are built (see `docs/milestones/MILESTONES.md`; 10 to 13 wait for the owner's check). Google (the earlier milestone 11), the sign-up form, going online (Vercel, Neon) and joining the Excel with the control panel are in the backlog. Everything built so far, function by function, and the whole backlog: `docs/PROJECT_SUMMARY.md`. Every build ends with `update_excel.bat` (the updated Excel copy + CHECK OK). GitHub: connected since 28 Nov 2026; `release.bat` uploads every version. Brief approved 25 Nov 2026 (`docs/BRIEF.md`).

## Overview

A web app with the same kind of features as damping.asia (studied in `docs/studies/REFERENCE_STUDY.md`), built for Capy
Course with the CapyCourse Excel rules (`docs/studies/CAPYCOURSE_EXCEL_STUDY.md`). Three roles: admin tutor (owner),
tutor, student (one student account, also used by the parents). English / Indonesian, IDR / NTD, GMT+7 / GMT+8. Runs on this PC; going online (Vercel and Neon, free plans) is in the backlog; later joined with the Financial Plan
Automation control panel.

## Milestones

See `docs/milestones/MILESTONES.md`.

## Rules for this project

- The guideline `CLAUDE-Ansell.md`, plus the special rules in `CLAUDE.md`.
- Real CapyCourse data may be used in the app (owner, 25 Nov 2026), but stays in the app's database (on this PC:
  `data/`; online: the owner's Neon database), never in git, docs, chat or test output.
- The Excel: the app reads it by import (preview first) and writes only the typed fields, into the updated copy
  (Data page) and, since 0.17, into the one file in the owner's shared OneDrive folder (by itself; edits typed in the
  Excel pause it until imported). The Financial Plan Automation files are never written.

## How to run

- This PC: `start.bat` → http://localhost:5055. Tests: `test.bat`. Excel copy + check: `update_excel.bat`.
- Release: `release.bat "what changed"` (tests, privacy check, commit, push to GitHub).
- Screenshots of every page type: `.venv\Scripts\python.exe scripts\take_screenshots.py <folder>`.
