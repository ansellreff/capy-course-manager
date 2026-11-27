# Project plan: Capy Course Manager

**Status (27 Nov 2026):** milestones 1–4 built, plus the fixes from the owner's review of milestone 4 (version 0.6:
month chooser, salary payment only after the month's review, brand settings, slip like the Excel with a layout
designer, also in the Excel copy), run on this PC with the owner's real data imported (18 tutors, 163 students, 217
courses, the 2026 tutors' pay: 2,635 rows, 74 salary payments). Milestone 4 done (owner, 27 Nov 2026).
Milestone 5: the local part built (version 0.7: safer sign-in, phone install, daily self-check, invitations), done (owner, 27 Nov 2026); going online and GitHub are on hold (owner). Milestone 6 (Money overview, 0.8)
done; milestone 7 (WhatsApp messages, 0.9) and milestone 8 (expenses and net income, free slots and weekly load, 0.10) built, waiting for the owner's review; milestones 9–11 planned (`docs/milestones/MILESTONES.md`). Every build ends with
`update_excel.bat` (the updated Excel copy + its check). GitHub and Vercel come at the end (owner, 26 Nov 2026:
build locally first; no commits or pushes until then). Brief approved 25 Nov 2026 (`docs/BRIEF.md`).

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
