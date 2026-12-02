# Milestone 14: the Excel file in OneDrive, kept up to date by itself (version 0.17, restart)

**Built:** 2 Dec 2026 · **Status:** done (owner, 2 Dec 2026: "all good"). Owner (2 Dec 2026): "I give you a
shareable and editable folder of my OneDrive … then I'll give you an authorization to my OneDrive account, then every
change happened on the selected file inside that folder will be updated automatically for every processed data inside
the webapp." Questions and answers: `docs/archive/ONEDRIVE_SYNC_STUDY.md` (QA–QC, Q1–Q9).

## What was built

- **Replaced the first 0.17** (`linked_excel.py`: the file through the OneDrive folder on this PC, updated after a
  preview; "not what I expected").
- **Sign-in** (`capy/onedrive.py`): Microsoft's code sign-in for personal accounts (microsoft.com/link), the same
  public app and permission as Financial Plan Automation (`Files.ReadWrite offline_access`); the refresh token renews
  itself. Plain urllib, no new library, no cost.
- **Folder and file:** the folder link (filled in), the folder's Excel files and subfolders, *Use this file*. The app
  writes only that file.
- **Sync** (`capy/onedrive_sync.py`):
  - update every N minutes / hours / days (typed by the owner) when the app changed, or *Update now*: the file's
    details → paused if saved by someone else since → download → `export()` + `verify()` on that copy → upload with
    If-Match (refused if saved meanwhile) → backups (newest 20) for *Undo last update*, Export log ("OneDrive"),
    change log;
  - check every N minutes / hours / days, or *Check now*: edits saved in the Excel pause the updates; a red card on
    Home and the Data page; *Import from OneDrive* = the usual preview, note, checkpoint and log; then the updates go
    on;
  - a timer in `app.py` (this PC only; once, also with the reloader); practice data never in.
- **The three cases of the owner's file** (before its first import):
  - QA: a course whose written name changes on import renames that tutor's lesson rows (app at once; Excel at the next
    update through `name_aliases`); the import note shows "Lesson rows renamed";
  - QB: two Setup rows with the same nickname and tutor but different full names are two courses
    (`importer.match_courses`, `excel_export.setup_rows`, the import note);
  - QC: "(nickname)" only when the same full name and tutor have different nicknames (`student_names.written_names`,
    the Excel formula upgraded once by `excel_export.upgrade_written`); rows repeating each other are one course; an
    old "Full name (nickname)" cell becomes the current name (`student_names.name_keys`).
- **Private:** every `onedrive_` setting (sign-in, link, file) stays out of backups.

## How to check it (acceptance checklist)

- [ ] Data → Excel file in OneDrive → *Sign in with Microsoft* → the code on microsoft.com/link → Accept: "Signed in".
- [ ] *Open folder* → *Use this file* next to Capy Course Management Excel.xlsx.
- [ ] *Import from OneDrive* → the preview shows your new rows, "Lesson rows renamed" (49) and the two separate
      children → *Import now* → the card says *Up to date*.
- [ ] *Update now* → the file in OneDrive (Excel online) shows the app's data; no "(nickname)" after a name whose Setup row only repeats.
- [ ] Change a price in the app → after the time you set, the file has it, by itself.
- [ ] Type a cell in Excel online → *Check now* → the red card → *Import from OneDrive* → *Import now* → updates go on.
- [ ] *Undo last update* puts the file back.

## What was checked

- 161 automatic tests (9 new in `tests/test_onedrive.py` with a fake OneDrive: sign-in, folder, file, import, the
  timer and the typed times, pause on Excel edits, a save in the meantime, a failed check, undo, an ended sign-in,
  practice data; 4 new in `tests/test_full_names.py` for QA, QB, QC and the formula upgrade).
- The owner's OneDrive file, on a temporary copy of the database: import → 11 students added (row 230 its own course),
  49 lesson rows renamed, CW42 matched, the salary and money checks equal to the Excel (0 differences); the copy made
  from it CHECK OK (50 lesson names converted). The real app was not touched.
- Screenshots PC / phone × light / dark (Data page with the OneDrive card, Home with the red card).
- **With the owner, 2 Dec 2026:** signed in, file chosen, imported from OneDrive (49 lesson rows renamed); the first
  update went out by the timer (export log #15). Found and fixed on the way:
  - the download sent the sign-in key to OneDrive's download server (shown as "sign-in ended");
  - a file open for editing (HTTP 423) made the timer retry every 15 seconds: now every 2 minutes;
  - Excel saving the file by itself was read as an edit: now only typed cells count;
  - two updates at once from two programs: now a database lock.

  The file in OneDrive, read back:
  - that tutor's lessons: 0 with the old name, 53 with the new one;
  - rows 172 / 230 kept apart;
  - CW42 without the bracket;
  - after a full recalculation in Excel: 0 error cells and 0 "not tagged" rows.
- **Afterwards, the same day (part of 0.17):** the repeated Setup row 233 removed in the OneDrive file at the owner's request (Excel shifted the rows below up; checked: one row fewer, every other typed value the same, CHECK OK, 0 errors after a recalculation; the version before kept for Undo). A second import had set 50 renamed lesson rows back to the old name: every import now applies all kept old names (test added); after Import from OneDrive (log #10) an import changes nothing. 163 tests.
