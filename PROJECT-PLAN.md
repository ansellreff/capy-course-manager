# Project plan: Capy Course Manager

**Status (25 Nov 2026):** milestone 1 built (version 0.1), runs on this PC; waiting for the owner's review and
the GitHub / Vercel setup clicks. Brief approved 25 Nov 2026 (`docs/BRIEF.md`).

## Overview

A web app with the same kind of features as damping.asia (studied in `docs/reference-study.md`), built for Capy
Course with the CapyCourse Excel rules (`docs/capycourse-excel-study.md`). Three roles: admin tutor (owner),
tutor, student/parent. English / Indonesian, IDR / NTD, GMT+7 / GMT+8. Online on Vercel (free plan) with a Neon
database (free plan); later joined with the Financial Plan Automation control panel.

## Milestones

See `docs/milestones/README.md`.

## Rules for this project

- The guideline `CLAUDE-Ansell.md`, plus the special rules in `CLAUDE.md`.
- Real CapyCourse data may be used in the app (owner, 25 Nov 2026), but stays in the app's database (on this PC:
  `data/`; online: the owner's Neon database), never in git, docs, chat or test output.
- The Excel file is only read (import from a downloaded copy); the app never writes into it until the joining
  milestone, and then only the typed fields.

## How to run

- This PC: `start.bat` → http://localhost:5055. Tests: `test.bat`.
- Release: `release.bat "what changed"` (tests, privacy check, commit, push; Vercel deploys from GitHub).
- Screenshots of every page type: `.venv\Scripts\python.exe scripts\screenshots.py <folder>`.
