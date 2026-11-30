"""Version 0.13 (owner, 28 Nov 2026): the WORKFLOW sheet of the updated Excel copy explains the newer sheets and the
steps with the app; the owner's own rows stay word for word; a copy of a copy does not add the lines twice.
MADE-UP data only."""
import os
import zipfile
from io import BytesIO

from openpyxl import load_workbook

from capy import excel_workflow as xw
from capy.db import get_db
from capy.excel_export import export, sheet_paths, verify
from test_tutor_pay import import_bytes

OWN = [("B3", "PENJELASAN SHEET"), ("B5", "A"), ("C5", "Made-up explanation A"), ("B6", "B"),
       ("C6", "Made-up explanation B"), ("B11", "ALUR KERJA"), ("B12", 1), ("C12", "Made-up step one"),
       ("B13", 2), ("C13", "Made-up step two")]


def workbook_with_workflow() -> bytes:
    from test_excel_export import workbook
    wb = load_workbook(BytesIO(workbook()))
    ws = wb.create_sheet("WORKFLOW", 0)
    for ref, value in OWN:
        ws[ref] = value
    ws.column_dimensions["C"].width = 111
    out = BytesIO()
    wb.save(out)                                          # a made-up test workbook only
    return out.getvalue()


def test_the_workflow_sheet_explains_the_new_sheets_and_keeps_the_owners_rows(admin, app, tmp_path):
    import_bytes(admin, workbook_with_workflow())
    with app.app_context():
        db = get_db()
        src_dir = os.path.join(app.config["EXCEL_DIR"], "source")
        source = os.path.join(src_dir, sorted(os.listdir(src_dir))[0])
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        report = export(db, source, first)
        assert report["workflow"] == f"WORKFLOW_CHANGE NOTE: {len(xw.LETTERS) + len(xw.STEPS) + 2} lines from the app"
        assert verify(db, first, source) == []
        export(db, first, second)                                       # a copy of a copy
        assert verify(db, second, first) == []
    ws = load_workbook(second)["WORKFLOW_CHANGE NOTE"]   # renamed in the copy (0.14)
    texts = [(ws.cell(r, 2).value, ws.cell(r, 3).value) for r in range(1, ws.max_row + 1) if ws.cell(r, 3).value]
    assert texts[:2] == [("A", "Made-up explanation A"), ("B", "Made-up explanation B")]     # the owner's, first
    assert texts[2] == ("C", xw.LETTERS[0]) and texts[2 + len(xw.LETTERS) - 1][0] == chr(ord("C") + len(xw.LETTERS) - 1)
    steps = [t for t in texts if isinstance(t[0], (int, float))]
    assert [int(n) for n, _ in steps] == list(range(1, 3 + len(xw.STEPS)))                 # 1, 2, then 3 ...
    assert steps[0][1] == "Made-up step one" and steps[2][1] == xw.STEPS[0]
    assert sum(1 for _b, c in texts if c == xw.STEPS[-1]) == 1                            # once, also in the copy
    head = next(r for r in range(1, ws.max_row + 1) if ws.cell(r, 2).value == "ALUR KERJA")
    last_letter = max(r for r in range(1, head) if ws.cell(r, 3).value)
    assert head > last_letter + 1                                                          # below the explanations
    assert ws.column_dimensions["D"].hidden                                                # the mark column
    with zipfile.ZipFile(second) as z:
        xml = z.read(sheet_paths(z)["WORKFLOW_CHANGE NOTE"]).decode()
    assert "CAPY FINANCE" in xml and "#REF!" in xml                                        # BANK ACCOUNT explained


def test_a_workflow_sheet_in_another_layout_is_left_alone():
    xml = ('<worksheet><sheetData><row r="1"><c r="B1" t="inlineStr"><is><t>Something else</t></is></c></row>'
           '</sheetData></worksheet>')
    assert xw.build(xml, []) is None


def test_the_explanations_follow_the_workbooks_own_columns():
    """0.16: with Setup Q:S inserted and RECORDS' Slip number column, the app's lines name the moved letters and
    explain both; an old workbook keeps the old lines."""
    from capy.setup_layout import from_cells, salary_columns
    assert xw.texts() == (xw.LETTERS, xw.STEPS)
    old = from_cells([None] * 15 + ["Student", "Teacher (the tag)"])
    assert xw.texts(old, salary_columns([])) == (xw.LETTERS, xw.STEPS)
    new = from_cells([None] * 15 + ["Student", "Full name", "WA Number", "LINE ID", "Teacher (the tag)"])
    cols = salary_columns(["Teacher", "Month", "Paid on", "Amount", "Paid from", "Slip number (automatic)", "Note",
                           None, None, None, None, "Entered by"])
    letters, steps = xw.texts(new, cols)
    assert "(AY:BC)" in letters[0] and "AF18-AF26" in letters[0]                  # the Setup blocks, moved
    assert "kolom Q, R, S" in letters[1] and "mata uang di AD" in letters[1]      # the full names
    assert "kolom Z Slip number" in letters[2] and "Note ada di AA, Entered by di AF" in letters[2]
    assert len(letters) == len(xw.LETTERS) + 2 and "SETUP BK:BM" in steps[1]
