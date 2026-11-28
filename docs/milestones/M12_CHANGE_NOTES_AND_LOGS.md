# Milestone 12: change notes and logs (version 0.14)

**Built:** 28 Nov 2026 · **Status:** built, waiting for the owner's check. Owner (28 Nov 2026): "if any import happens
… show me the difference between the current webapp data and the data from Excel"; "an export note on the Workflow
sheet, change the sheet to WORKFLOW_CHANGE NOTE"; "an export log … I can modify the log by deleting the export file I
don't need"; "both import and export log".

## What was built

- **Import note** (`capy/change_notes.py` `import_note`): in the import preview, item by item: New / Changed (before →
  after) / Removed (only the Excel's lesson rows and salary payments of its year). Parts: tutors, students and courses
  (also the currency), course rates, settings, payment accounts and starting balances, teaching hours, lesson rows,
  salary payments, new expenses.
- **Import log** (table `import_log`): every import, with the workbook as imported (`excel/source/capycourse_source_<date>_<time>.xlsx`,
  never overwritten) and its note; after *Import now* the note opens by itself.
- **Export note** (`snapshot`, `export_note`, `diff`): each copy compared with the previous export of the same kind
  (real / practice); written into the copy's sheet **WORKFLOW_CHANGE NOTE** (the owner's WORKFLOW renamed in the copy;
  section CATATAN PERUBAHAN (CHANGE NOTE), at most 400 lines, marked in the hidden column D so a copy of a copy
  replaces it).
- **Export log** (table `export_log`): every copy kept (the old "only the newest stays" is gone), from the Data page
  and from `update_excel.bat`, with number, date, who, real / practice, size, the note and the snapshot.
- **Data page:** Export log and Import log, each entry with its note page, *Download* and *Delete* (confirm page; one
  file at a time; deleting the newest imported workbook is warned about); files made before the logs are listed too.
- The logs are not in backups (they describe the files on this PC); each deletion is in the change log.

## How to check it (acceptance checklist)

- [ ] Data → Import a workbook in which you changed something → the preview's *Import note* shows it, before → after.
- [ ] *Import now* → the import note opens; Data → Import log lists it.
- [ ] Change something in the app → Data → Download updated Excel → open the copy → sheet **WORKFLOW_CHANGE NOTE** →
      *CATATAN PERUBAHAN* lists the change.
- [ ] Data → Export log: both copies are there; open the note; delete the older one (confirm page).

## What was checked

- 140 automatic tests (6 new in `tests/test_logs.py`: the diff, the import note and log, the export note in the sheet
  and the log, deleting after the confirm page, the warning for the workbook in use, files made before the log).
- The owner's real data: `update_excel.bat` CHECK OK, logged as export #1 (the first with a change note); a second
  export compared with #1 said 0 new, 0 changed, 0 removed (that test copy was removed by its exact name). In the
  installed Excel the copy opens with the sheet WORKFLOW_CHANGE NOTE, the change note at row 28, column D hidden.
- Screenshots PC / phone × light / dark (the Data page, the note pages).
