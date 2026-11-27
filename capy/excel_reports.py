"""CAPY LESSON REPORTS (milestone 7): every reported lesson of the workbook's year as one formatted sheet in the
updated Excel copy (owner: the core features in the one Excel file). The tutor's notes are left out, like in the
message shared with the student. Practice (made-up) people never go in. Same look as CAPY FINANCE (excel_money)."""
from .excel_money import Grid, Styles, col, serial

SHEET = "CAPY LESSON REPORTS"
COLS = (("Date", 13), ("Teacher", 18), ("Student", 26), ("Subject", 14), ("Attendance", 13), ("Sessions", 10),
        ("Topic", 40), ("Homework", 40), ("Shared with student", 16))
ATTENDANCE = {"present": "Present", "absent": "Absent", "excused": "Excused"}
HEAD_ROW = 4


def reports(db, year: str, practice: bool = False) -> list[dict]:
    """The reported lessons of the year (not practice people), oldest first. The subject follows the CapyCourse
    rule (the course's own, else its tutor's), like everywhere in the app (tutor_pay.Rules)."""
    from .money import current_rate
    from .tutor_pay import Rules
    rows = db.all("SELECT l.id, l.day, l.attendance, l.sessions, l.topic, l.homework, l.report_shared_at, "
                  "l.student_id, l.tutor_id, l.price, u.name AS student, tu.name AS tutor FROM lessons l "
                  "JOIN students st ON st.id = l.student_id JOIN users u ON u.id = st.user_id "
                  "LEFT JOIN tutors t ON t.id = l.tutor_id LEFT JOIN users tu ON tu.id = t.user_id "
                  "WHERE l.attendance IS NOT NULL AND l.day LIKE ? " +
                  ("" if practice else "AND COALESCE(u.is_practice, 0) = 0 AND COALESCE(tu.is_practice, 0) = 0 ") +
                  "ORDER BY l.day, l.start_utc", year + "%")
    if rows:
        rules = Rules.from_db(db, current_rate(db, fetch=False)["idr_per_ntd"])
        for r in rows:
            r["subject"] = rules.lesson(r)["subject"]
    return rows


def build(rows: list[dict], year: str, made: str, styles_xml: str, brand_rgb: tuple[str, str],
          practice: bool = False) -> tuple[str, str, int]:
    """-> (sheet XML, styles XML, last row)."""
    st = Styles(styles_xml)
    dark, soft = brand_rgb
    s_title = st.get(size=16, bold=True, color="FFFFFF", fill=dark, border=None)
    s_note = st.get(size=9, italic=True, color="595959", border=None, v="top", wrap=True)
    s_head = st.get(bold=True, fill="E7E6E6", h="center", wrap=True)
    s_text = st.get(v="top", wrap=True)
    s_center = st.get(h="center", v="top")
    s_day = st.get(h="center", v="top", fmt="d mmm yyyy")
    s_absent = st.get(h="center", v="top", color="B42335", bold=True)
    s_count = st.get(h="center", v="top", fmt='#,##0.##;-#,##0.##;"-"')
    g = Grid()
    last_col = col(len(COLS))
    g.text("A1", f"CAPY LESSON REPORTS · {year}" + ("  ·  PRACTICE COPY (made-up data included)" if practice else ""),
           s_title)
    g.text("A2", (f"Made by Capy Course Manager on {made}: every lesson reported in the app this year (date, "
                  "teacher, student, attendance, sessions, topic, homework, when it was shared with the student). "
                  "The tutors' notes stay in the app. Use the filter buttons in the header row to find a student "
                  "or a month."), s_note)
    for r in (1, 2):
        for c in range(2, len(COLS) + 1):
            g.blank(f"{col(c)}{r}", s_title if r == 1 else s_note)
        g.merges.append(f"A{r}:{last_col}{r}")
    g.heights[1], g.heights[2] = 30, 36
    for i, (name, _w) in enumerate(COLS, start=1):
        g.text(f"{col(i)}{HEAD_ROW}", name, s_head)
    r = HEAD_ROW
    for x in rows:
        r += 1
        g.num(f"A{r}", serial(x["day"]), s_day)
        g.text(f"B{r}", x["tutor"] or "", s_text)
        g.text(f"C{r}", x["student"] or "", s_text)
        g.text(f"D{r}", x["subject"] or "", s_text)
        g.text(f"E{r}", ATTENDANCE.get(x["attendance"], x["attendance"]), s_center if x["attendance"] == "present"
               else s_absent)
        g.num(f"F{r}", x["sessions"] or 1, s_count)
        g.text(f"G{r}", x["topic"] or "", s_text)
        g.text(f"H{r}", x["homework"] or "", s_text)
        if x["report_shared_at"]:
            g.num(f"I{r}", serial(x["report_shared_at"][:10]), s_day)
        else:
            g.blank(f"I{r}", s_center)
    if not rows:
        r += 1
        g.text(f"A{r}", "No lesson reported in the app this year yet.", s_note)
        g.merges.append(f"A{r}:{last_col}{r}")
    last = r
    cols = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, (_n, w) in enumerate(COLS, 1))
    merges = "".join(f'<mergeCell ref="{m}"/>' for m in g.merges)
    auto = f'<autoFilter ref="A{HEAD_ROW}:{last_col}{max(last, HEAD_ROW)}"/>' if rows else ""
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           f'<sheetPr><tabColor rgb="FF{dark}"/><pageSetUpPr fitToPage="1"/></sheetPr>'
           f'<dimension ref="A1:{last_col}{last}"/>'
           '<sheetViews><sheetView showGridLines="0" workbookViewId="0">'
           f'<pane ySplit="{HEAD_ROW}" topLeftCell="A{HEAD_ROW + 1}" activePane="bottomLeft" state="frozen"/>'
           '</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
           f'<cols>{cols}</cols><sheetData>{g.xml()}</sheetData>{auto}'
           f'<mergeCells count="{len(g.merges)}">{merges}</mergeCells>'
           '<printOptions horizontalCentered="1"/>'
           '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.2" footer="0.2"/>'
           '<pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/>'
           '</worksheet>')
    return xml, st.xml, last
