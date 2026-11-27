"""CAPY EXPENSES (milestone 8): the operating expenses as a TYPED sheet of the one updated Excel copy (blue header =
you type, like the CapyCourse sheets; grey = automatic). Written inside the file (never re-saved by a library).

Rows 5-504: A date · B category (dropdown, the list in J) · C what for · D amount (in the account's currency) · E paid
from (dropdown: the payment accounts, Setup AV6:AV25) · F note | G amount IDR (formula: an NTD account x Setup AC16)
· H Entered by. Rows the app wrote say "App · <who> · expense #<id>" in H; a row typed in Excel (H empty) comes into
the app on import (importer). The year's expenses only, like the other app sheets; CAPY FINANCE part 8 sums G."""
from .excel_money import Grid, Styles, col, esc, serial

SHEET = "CAPY EXPENSES"
HEAD_ROW, FIRST, LAST = 4, 5, 504
CAT_COL, CAT_FIRST, CAT_LAST = "J", 5, 54
COLS = (("Date", 13), ("Category", 20), ("What for", 34), ("Amount", 14), ("Paid from", 22), ("Note", 30),
        ("Amount IDR", 16), ("Entered by", 26))
TYPED = "ABCDEF"
MARK = "expense #"
S = "'CAPYCOURSE SETUP'!"
RP = '"Rp "#,##0;-"Rp "#,##0;"-"'
AMOUNT = '#,##0.##;-#,##0.##;"-"'
TYPED_FILL, AUTO_FILL = "DDEBF7", "E7E6E6"            # blue = you type, grey = automatic (like the CapyCourse sheets)


def ref(c: str) -> str:
    """A column's rows in use on this sheet, as a range other sheets can read (bounded, never a whole column)."""
    return f"'{SHEET}'!${c}${FIRST}:${c}${LAST}"


def idr_formula(r: int) -> str:
    return (f'IF(D{r}="","",IF(IFERROR(INDEX({S}$AZ$6:$AZ$25,MATCH(E{r},{S}$AV$6:$AV$25,0)),"IDR")="NTD",'
            f'D{r}*{S}$AC$16,D{r}))')


def mark(e: dict) -> str:
    return f"App · {e.get('created_by') or 'admin'} · {MARK}{e['id']}"


def build(items: list[dict], categories: list[str], year: str, made: str, styles_xml: str,
          brand_rgb: tuple[str, str], practice: bool = False) -> tuple[str, str, int]:
    """items: the year's expenses (expenses.rows: with currency and idr). -> (sheet XML, styles XML, rows used)."""
    st = Styles(styles_xml)
    dark, _soft = brand_rgb
    s_title = st.get(size=16, bold=True, color="FFFFFF", fill=dark, border=None)
    s_note = st.get(size=9, italic=True, color="595959", border=None, v="top", wrap=True)
    s_typed_head = st.get(bold=True, fill=TYPED_FILL, h="center", wrap=True)
    s_auto_head = st.get(bold=True, fill=AUTO_FILL, h="center", wrap=True)
    s_text = st.get(v="top", wrap=True)
    s_day = st.get(h="center", v="top", fmt="d mmm yyyy")
    s_amount = st.get(h="right", v="top", fmt=AMOUNT)
    s_idr = st.get(h="right", v="top", fmt=RP, fill="F2F2F2")
    s_auto = st.get(v="top", color="595959", fill="F2F2F2")
    g = Grid()
    last_col = col(len(COLS))
    g.text("A1", f"CAPY EXPENSES · {year} · OPERATING EXPENSES" + ("  ·  PRACTICE COPY" if practice else ""), s_title)
    g.text("A2", (f"Made by Capy Course Manager on {made}. The operating expenses (CAPY FINANCE: net income = gross profit − operating expenses). Blue columns: you type (date, category, what for, amount in "
                  "the account's currency, paid from, note). Grey: automatic (Amount IDR; Entered by). A row you add "
                  "here comes into the app when you import this file on the Data page. Categories: column J."), s_note)
    for r in (1, 2):
        for c in range(2, len(COLS) + 1):
            g.blank(f"{col(c)}{r}", s_title if r == 1 else s_note)
        g.merges.append(f"A{r}:{last_col}{r}")
    g.heights[1], g.heights[2] = 30, 40
    for i, (name, _w) in enumerate(COLS, start=1):
        g.text(f"{col(i)}{HEAD_ROW}", name, s_typed_head if col(i) in TYPED else s_auto_head)
    g.text(f"{CAT_COL}{HEAD_ROW}", "Categories", s_typed_head)
    cats = {e["category"] for e in items}
    for i, name in enumerate(list(categories) + sorted(c for c in cats if c not in categories)):
        if CAT_FIRST + i <= CAT_LAST:
            g.text(f"{CAT_COL}{CAT_FIRST + i}", name, s_text)
    for i, e in enumerate(items[:LAST - FIRST + 1]):
        r = FIRST + i
        g.num(f"A{r}", serial(e["day"]), s_day)
        g.text(f"B{r}", e["category"], s_text)
        g.text(f"C{r}", e["what"], s_text)
        g.num(f"D{r}", e["amount"], s_amount)
        g.text(f"E{r}", e["paid_from"] or "", s_text) if e["paid_from"] else g.blank(f"E{r}", s_text)
        g.text(f"F{r}", e["note"] or "", s_text) if e["note"] else g.blank(f"F{r}", s_text)
        g.formula(f"G{r}", idr_formula(r), e["idr"], s_idr)
        g.text(f"H{r}", mark(e), s_auto)
    for r in range(FIRST + len(items), LAST + 1):           # empty rows: ready to type, Amount IDR follows
        g.blank(f"A{r}", s_day)
        for c in "BCEF":
            g.blank(f"{c}{r}", s_text)
        g.blank(f"D{r}", s_amount)
        g.formula(f"G{r}", idr_formula(r), "", s_idr, text=True)
        g.blank(f"H{r}", s_auto)
    used = FIRST + len(items) - 1
    widths = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, (_n, w) in enumerate(COLS, 1))
    widths += '<col min="9" max="9" width="3" customWidth="1"/><col min="10" max="10" width="24" customWidth="1"/>'
    merges = "".join(f'<mergeCell ref="{m}"/>' for m in g.merges)
    checks = ('<dataValidations count="3">'
              f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorTitle="Category" '
              f'error="Choose a category from column J (add new ones there)." sqref="B{FIRST}:B{LAST}">'
              f'<formula1>${CAT_COL}${CAT_FIRST}:${CAT_COL}${CAT_LAST}</formula1></dataValidation>'
              f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorTitle="Paid from" '
              f'error="Choose one of the payment accounts (Setup AV6:AV25)." sqref="E{FIRST}:E{LAST}">'
              f'<formula1>{esc(S)}$AV$6:$AV$25</formula1></dataValidation>'
              f'<dataValidation type="date" operator="greaterThan" allowBlank="1" showErrorMessage="1" '
              f'errorTitle="Date" error="Type a date, e.g. 3 Nov {year}." sqref="A{FIRST}:A{LAST}">'
              '<formula1>1</formula1></dataValidation></dataValidations>')
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           f'<sheetPr><tabColor rgb="FF{dark}"/><pageSetUpPr fitToPage="1"/></sheetPr>'
           f'<dimension ref="A1:{CAT_COL}{LAST}"/>'
           '<sheetViews><sheetView showGridLines="0" workbookViewId="0">'
           f'<pane ySplit="{HEAD_ROW}" topLeftCell="A{FIRST}" activePane="bottomLeft" state="frozen"/>'
           '</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
           f'<cols>{widths}</cols><sheetData>{g.xml()}</sheetData>'
           f'<autoFilter ref="A{HEAD_ROW}:{last_col}{max(used, FIRST)}"/>'
           f'<mergeCells count="{len(g.merges)}">{merges}</mergeCells>{checks}'
           '<printOptions horizontalCentered="1"/>'
           '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.2" footer="0.2"/>'
           '<pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/>'
           '</worksheet>')
    return xml, st.xml, used


def typed_rows(ws) -> list[dict]:
    """The rows of the sheet (openpyxl, values only): typed values + whether the app wrote them (H)."""
    import re
    from .importer import _amount, _day, _text
    out = []
    for i, r in enumerate(ws.iter_rows(min_row=FIRST, max_row=LAST, min_col=1, max_col=8, values_only=True),
                          start=FIRST):
        r = list(r) + [None] * (8 - len(r))
        day, what, amount = _day(r[0]), _text(r[2]), _amount(r[3])
        if not (day or what or amount):
            continue
        m = re.search(rf"{MARK}(\d+)", _text(r[7]))
        out.append({"row": i, "day": day, "category": _text(r[1]) or "Other", "what": what, "amount": amount,
                    "paid_from": _text(r[4]) or None, "note": _text(r[5]) or None,
                    "app_id": int(m.group(1)) if m else None})
    return out
