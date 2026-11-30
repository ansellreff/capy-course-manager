"""CAPY FINANCE (owner, 27 Nov 2026; named CAPY BILLED MONEY in 0.8-0.10): the Finance figures as ONE formatted
sheet inside the updated Excel copy, not a separate file. Written inside the file (never re-saved by a library).

The numbers the Excel can work out itself are FORMULAS on CAPYCOURSE RECORDS (the same rules: RECORDS O "Student
paid", P, Q, T "Received", J month, rows 114-122 and 126-130), with the app's numbers as their starting values, so
the sheet stays right when lessons are typed in Excel. Only what the Excel cannot know is written as values, marked
"(app)": lessons paid in advance (still to come), no shows, and the list of who still owes on that day."""
import re
from datetime import date

from .excel_slip import _list, _put

SHEET = "CAPY FINANCE"
OLD_SHEET = "CAPY BILLED MONEY"                   # its name in 0.8-0.10: renamed in a copy of such a copy
R, S = "'CAPYCOURSE RECORDS'!", "'CAPYCOURSE SETUP'!"
LAST_COL = "N"                                    # A label, B:M Jan..Dec, N total
MONTH_LINES = ("billed", "pay", "bonus", "kept", "sessions", "tutors", "students", "salaries_paid", "still_to_pay")
RECORDS_ROW = {"billed": 114, "pay": 115, "bonus": 116, "kept": 117, "sessions": 118, "tutors": 119,
               "students": 120, "salaries_paid": 121, "still_to_pay": 122}
COUNTS = ("sessions", "tutors", "students")
RP = '"Rp "#,##0;-"Rp "#,##0;"-"'
CNT = '#,##0;-#,##0;"-"'
NTD = '"NTD "#,##0.00;-"NTD "#,##0.00;"-"'
DAY = 'd mmm yyyy'


# The sheet's words: the app's finance terms (owner, 27 Nov 2026), each with the RECORDS word it comes from. The full
# list of old -> new words, for the later move into the Financial Management file: docs/FINANCE_TERMS.md.
TEXTS = {
    "title": "CAPY FINANCE · {year}", "practice_title": "  ·  PRACTICE COPY (made-up data included)",
    "note": ("Made by Capy Course Manager on {day}. Finance terms with the RECORDS words they come from: Revenue = "
             "Students paid, Tutor fees = Teachers' pay, Gross profit = CapyCourse keeps, Cash received = Received. "
             "The numbers are formulas on CAPYCOURSE RECORDS and CAPY EXPENSES and update when Excel recalculates. "
             "Lines marked (app) are from the app on that day. Practice (made-up) data is never in this file."),
    "s_account": "1 · ACCOUNT BALANCES (starting balance + total deposits − total withdrawals = current balance)",
    "s_month": "2 · INCOME STATEMENT PER MONTH (RECORDS rows 114-122, CAPY EXPENSES)",
    "s_operations": "Operating figures",
    "s_subject": "3 · REVENUE BY SUBJECT",
    "s_student": "4 · REVENUE BY STUDENT, {year}",
    "s_owing": "5 · RECEIVABLES (app, {day})",
    "s_expenses": "6 · OPERATING EXPENSES BY CATEGORY (CAPY EXPENSES)",
    "s_app": "7 · FROM THE APP ({day})",
    "line": "Line item", "total": "Total", "subject": "Subject", "student": "Student", "sessions": "Sessions",
    "paid": "Paid IDR", "owed": "Outstanding IDR", "account": "Account", "currency": "Currency",
    "opening": "Starting balance (account currency; Setup BI)", "opening_date": "Starting balance date (Setup BJ)",
    "in": "Total deposits IDR (RECORDS: cash received after the date)", "in_app": "(app) Deposits IDR, not in RECORDS yet",
    "out": "Withdrawals: salaries paid IDR (RECORDS U:Z)", "lesson_day": "Lesson",
    "balance_idr": "Current balance IDR", "balance": "Current balance (account currency)",
    "accounts_note": ("Current balance = starting balance (typed in Setup BH:BJ or in the app, on its date; none = "
                      "from 0 on the start date, which is not the bank's balance) + total deposits after that date "
                      "(cash received into the account) − total withdrawals (salaries and operating expenses paid "
                      "from it). (app): lessons paid but not taught yet are not in RECORDS."),
    "total_balance": "TOTAL CURRENT BALANCE IDR (all accounts)",
    "month_end": "Balance at the end of each month (account currency)",
    "month_end_app": ("Empty = before the starting date, or a month still to come. (app) deposits not in RECORDS yet "
                      "are included as numbers."),
    "no_accounts": "(app) No payment account yet.",
    "tutor": "Tutor", "amount": "Amount IDR", "age": "Age (days)",
    "nobody": "(app) Nothing outstanding: every lesson that took place is paid.",
    "owes_total": "{name}: outstanding",
    "ahead": "(app) Prepaid: lessons paid, still to come (count, amount)",
    "noshow": "(app) Unpaid no-shows this year (lessons)",
    "s_reminders": "Payment reminders sent and the payment rule",
    "reminders_n": "Reminders sent", "last_stage": "Last reminder", "last_day": "Sent on",
    "no_reminders": "(app) No payment reminder sent yet.",
    "overdue": "Students over the payment rule's days: {n}", "days_late": "{n} days late",
    "stages": {"before": "3 days before", "day": "On the day", "late3": "3 days late", "late7": "7 days late",
               "late14": "14 days late", "manual": "Reminded now"},
    "expenses": "Operating expenses IDR (CAPY EXPENSES)", "net_income": "Net income IDR (gross profit − operating expenses)",
    "per_category": "Category",
    "spent_acc": "Withdrawals: operating expenses IDR (CAPY EXPENSES)",
    "no_expenses": "(app) No operating expense this year yet.",
    "months": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "lines": {"billed": "Revenue IDR (RECORDS: Students paid)",
              "pay": "Tutor fees IDR, bonuses included (RECORDS: Teachers' pay)",
              "bonus": "of which bonuses IDR", "kept": "Gross profit IDR (RECORDS: CapyCourse keeps)",
              "sessions": "Sessions", "tutors": "Active tutors", "students": "Active students",
              "salaries_paid": "Salaries paid IDR", "still_to_pay": "Salaries payable IDR (from the start month)",
              "received": "Cash received IDR (RECORDS: Received, by the day received)",
              "owed": "Outstanding IDR (lessons taken place, from the start date)"},
}


def esc(text) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def col(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def used(c: str) -> str:
    """The rows in use of a RECORDS column, like RECORDS' own formulas (Setup AC12 = rows used)."""
    return f"{R}${c}$6:INDEX({R}${c}$6:${c}$10005,{S}$AC$12)"


def month_date(m: int) -> str:
    return f"DATE({S}$AC$11,{m},1)"


# ---------------------------------------------------------------- the look (styles added to the workbook)

class Styles:
    """Builds cell styles in styles.xml (fonts, fills, borders, number formats), each kept once."""

    def __init__(self, xml: str):
        self.xml = xml
        self.cache: dict = {}

    def _numfmt(self, code: str) -> int:
        m = re.search(r"<numFmts\b[^>]*?(/>|>(.*?)</numFmts>)", self.xml, re.S)
        attr = esc(code)
        if m and m.group(2):
            found = re.search(rf'<numFmt numFmtId="(\d+)" formatCode="{re.escape(attr)}"\s*/>', m.group(2))
            if found:
                return int(found.group(1))
        ids = [int(x) for x in re.findall(r'numFmtId="(\d+)"', m.group(0))] if m else []
        new = max([163] + ids) + 1
        item = f'<numFmt numFmtId="{new}" formatCode="{attr}"/>'
        if not m:
            at = self.xml.find(">", self.xml.find("<styleSheet")) + 1
            self.xml = self.xml[:at] + f'<numFmts count="1">{item}</numFmts>' + self.xml[at:]
        elif m.group(1) == "/>":
            self.xml = self.xml[:m.start()] + f'<numFmts count="1">{item}</numFmts>' + self.xml[m.end():]
        else:
            body = m.group(2) + item
            self.xml = self.xml[:m.start()] + f'<numFmts count="{body.count("<numFmt ")}">{body}</numFmts>' + \
                self.xml[m.end():]
        return new

    def get(self, size=10, bold=False, italic=False, color="1F2937", fill=None, border="thin", top=None,
            bottom=None, h="left", v="center", wrap=False, fmt=None) -> int:
        key = (size, bold, italic, color, fill, border, top, bottom, h, v, wrap, fmt)
        if key in self.cache:
            return self.cache[key]
        font = (f'<font>{"<b/>" if bold else ""}{"<i/>" if italic else ""}<sz val="{size}"/>'
                f'<color rgb="FF{color}"/><name val="Arial"/><family val="2"/></font>')
        self.xml, font_id = _put(self.xml, "fonts", font, "font")
        fill_id = 0
        if fill:
            self.xml, fill_id = _put(self.xml, "fills", f'<fill><patternFill patternType="solid"><fgColor rgb="FF{fill}"/>'
                                                       f'<bgColor indexed="64"/></patternFill></fill>', "fill")
        line = lambda side, style, c="BFBFBF": (f'<{side} style="{style}"><color rgb="FF{c}"/></{side}>'
                                                if style else f"<{side}/>")
        sides = {"left": border, "right": border, "top": top or border, "bottom": bottom or border}
        brd = (f'<border>{line("left", sides["left"])}{line("right", sides["right"])}'
               f'{line("top", sides["top"], "404040" if top == "double" else "BFBFBF")}'
               f'{line("bottom", sides["bottom"], color if bottom == "medium" else "BFBFBF")}<diagonal/></border>')
        self.xml, border_id = _put(self.xml, "borders", brd, "border")
        fmt_id = self._numfmt(fmt) if fmt else 0
        xf = (f'<xf numFmtId="{fmt_id}" fontId="{font_id}" fillId="{fill_id}" borderId="{border_id}" xfId="0" '
              f'applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
              f'<alignment horizontal="{h}" vertical="{v}"{" wrapText=\"1\"" if wrap else ""}/></xf>')
        self.xml, xf_id = _put(self.xml, "cellXfs", xf, "xf")
        self.cache[key] = xf_id
        return xf_id


# ---------------------------------------------------------------- the sheet

class Grid:
    """Rows of cells for the sheet XML."""

    def __init__(self):
        self.rows: dict[int, list] = {}
        self.heights: dict[int, float] = {}
        self.merges: list[str] = []

    def put(self, ref: str, xml: str):
        m = re.match(r"([A-Z]+)(\d+)", ref)
        self.rows.setdefault(int(m.group(2)), []).append((m.group(1), xml))

    def text(self, ref, value, s):
        self.put(ref, f'<c r="{ref}" s="{s}" t="inlineStr"><is><t xml:space="preserve">{esc(value)}</t></is></c>')

    def num(self, ref, value, s):
        if value is None or value == "":
            self.put(ref, f'<c r="{ref}" s="{s}"/>')
        else:
            v = round(value, 2) if isinstance(value, float) else value
            self.put(ref, f'<c r="{ref}" s="{s}"><v>{v}</v></c>')

    def formula(self, ref, f, cached, s, array=False, text=False):
        head = f'<f t="array" ref="{ref}">' if array else "<f>"
        if text:
            self.put(ref, f'<c r="{ref}" s="{s}" t="str">{head}{esc(f)}</f><v>{esc(cached or "")}</v></c>')
        else:
            v = round(cached, 2) if isinstance(cached, float) else (cached or 0)
            self.put(ref, f'<c r="{ref}" s="{s}">{head}{esc(f)}</f><v>{v}</v></c>')

    def blank(self, ref, s):
        self.put(ref, f'<c r="{ref}" s="{s}"/>')

    def xml(self) -> str:
        out = []
        for r in sorted(self.rows):
            cells = sorted(self.rows[r], key=lambda x: (len(x[0]), x[0]))
            ht = f' ht="{self.heights[r]}" customHeight="1"' if r in self.heights else ""
            out.append(f'<row r="{r}"{ht}>{"".join(x[1] for x in cells)}</row>')
        return "".join(out)


def build(numbers: dict, styles_xml: str, brand_rgb: tuple[str, str], has_block: bool) -> tuple[str, str, int]:
    """-> (sheet XML, styles XML, last row). numbers: from money_overview.sheet_numbers()."""
    st = Styles(styles_xml)
    dark, soft = brand_rgb
    s_title = st.get(size=16, bold=True, color="FFFFFF", fill=dark, border=None, v="center")
    s_note = st.get(size=9, italic=True, color="595959", border=None, v="top", wrap=True)
    s_section = st.get(size=12, bold=True, color=dark, fill=soft, border=None, bottom="medium")
    s_head = st.get(bold=True, fill="E7E6E6", h="center", wrap=True)
    s_head_l = st.get(bold=True, fill="E7E6E6", h="left")
    s_label = st.get()
    s_label_b = st.get(bold=True)
    s_app = st.get(italic=True, color="595959")
    s_money = st.get(h="right", fmt=RP)
    s_money_b = st.get(bold=True, h="right", fmt=RP)
    s_count = st.get(h="center", fmt=CNT)
    s_ntd = st.get(h="right", fmt=NTD)
    s_day = st.get(h="center", fmt=DAY)
    s_tot_l = st.get(bold=True, fill="F2F2F2", top="double")
    s_tot_m = st.get(bold=True, fill="F2F2F2", top="double", h="right", fmt=RP)
    s_tot_c = st.get(bold=True, fill="F2F2F2", top="double", h="center", fmt=CNT)
    s_tot_blank = st.get(fill="F2F2F2", top="double")
    g = Grid()
    year, made = numbers["year"], numbers["made"]
    tx = TEXTS

    def band(row, text, style, height=None):
        g.text(f"A{row}", text, style)
        for c in range(2, 15):
            g.blank(f"{col(c)}{row}", style)
        g.merges.append(f"A{row}:{LAST_COL}{row}")
        if height:
            g.heights[row] = height

    band(1, tx["title"].format(year=year) + (tx["practice_title"] if numbers.get("practice") else ""), s_title, 30)
    band(2, tx["note"].format(day=made), s_note, 42)
    from .excel_expenses import ref as xref

    # 1. account balances (owner, 28 Nov 2026: first, in the words of the BANK ACCOUNT sheet): the starting balance (Setup BH:BJ) on its date + cash in after it (RECORDS O by H "paid
    # into" and T "received"; ✓ / 0 = the lesson's date A) + what only the app knows − salaries paid (RECORDS U:Z) −
    # operating expenses (CAPY EXPENSES) = the balance, in rupiah and in the account's currency (NTD × Setup AC16)
    r = 4
    band(r, tx["s_account"], s_section, 22)
    r += 1
    band(r, tx["accounts_note"], s_note, 30)
    r += 1
    heads = (tx["account"], tx["currency"], tx["opening"], tx["opening_date"], tx["in"], tx["in_app"], tx["out"],
             tx["spent_acc"], tx["balance_idr"], tx["balance"])
    for c, h in zip("ABCDEFGHIJ", heads):
        g.text(f"{c}{r}", h, s_head_l if c == "A" else s_head)
    g.heights[r] = 66
    accounts = numbers["accounts"]
    if not accounts:
        r += 1
        g.text(f"A{r}", tx["no_accounts"], s_app)
    s_date = st.get(h="center", fmt='d mmm yyyy;;""')
    pay_rows = "'CAPYCOURSE RECORDS'!${0}$6:${0}$1005"          # RECORDS salary payments U:Z (rows 6-1005)
    for a in accounts:
        r += 1
        since = f"IF(N($D{r})=0,N({S}$AC$7),$D{r})"
        g.text(f"A{r}", a["account"], s_label)
        g.formula(f"B{r}", f'IFERROR(INDEX({S}$AZ$6:$AZ$25,MATCH($A{r},{S}$AV$6:$AV$25,0))&"","")', a["currency"],
                  s_label, text=True)
        g.formula(f"C{r}", f"IFERROR(N(INDEX({S}$BI$6:$BI$25,MATCH($A{r},{S}$BH$6:$BH$25,0))),0)",
                  a["opening"] or 0, s_ntd if a["currency"] == "NTD" else s_money)
        g.formula(f"D{r}", f"IFERROR(N(INDEX({S}$BJ$6:$BJ$25,MATCH($A{r},{S}$BH$6:$BH$25,0))),0)",
                  serial(a["opening_date"]) if a["opening_date"] else 0, s_date)
        g.formula(f"E{r}", f'SUMIFS({used("O")},{used("H")},$A{r},{used("T")},">="&MAX(1,{since}))'
                           f'+SUMIFS({used("O")},{used("H")},$A{r},{used("T")},"✓",{used("A")},">="&{since})'
                           f'+SUMIFS({used("O")},{used("H")},$A{r},{used("T")},0,{used("A")},">="&{since})',
                  a["in_excel"], s_money)
        g.num(f"F{r}", a["in_app"], s_money)
        g.formula(f"G{r}", f'SUMIFS({pay_rows.format("X")},{pay_rows.format("Y")},$A{r},'
                           f'{pay_rows.format("W")},">="&{since})', a["out"], s_money)
        g.formula(f"H{r}", f'SUMIFS({xref("G")},{xref("E")},$A{r},{xref("A")},">="&{since})', a["spent"], s_money)
        g.formula(f"I{r}", f'IF($B{r}="NTD",$C{r}*{S}$AC$16,$C{r})+E{r}+F{r}-G{r}-H{r}', a["balance_idr"], s_money_b)
        g.formula(f"J{r}", f'IF($B{r}="NTD",IF(N({S}$AC$16)=0,0,I{r}/{S}$AC$16),I{r})', a["balance"],
                  s_ntd if a["currency"] == "NTD" else s_money_b)
    if accounts:
        r += 1
        first_acc, last_acc = r - len(accounts), r - 1
        g.text(f"A{r}", tx["total_balance"], s_tot_l)
        for c in "BCDEFGHJ":
            g.blank(f"{c}{r}", s_tot_blank)
        g.formula(f"I{r}", f"SUM(I{first_acc}:I{last_acc})", sum(a["balance_idr"] for a in accounts), s_tot_m)
        # the balance at the end of each month (the BANK ACCOUNT sheet's month-end table): the same rule up to the
        # month's last day; empty before the starting date and for months still to come
        r += 2
        g.text(f"A{r}", tx["month_end"], st.get(bold=True, fill="E7E6E6", h="left", wrap=True))
        for m in range(1, 13):
            g.text(f"{col(m + 1)}{r}", tx["months"][m - 1], s_head)
        g.heights[r] = 30
        ends = {x["account"]: x for x in (numbers.get("month_end") or {}).get("accounts", [])}
        for i, a in enumerate(accounts):
            ar = first_acc + i
            r += 1
            g.formula(f"A{r}", f"$A${ar}", a["account"], s_label, text=True)
            me = ends.get(a["account"], {"balances": {}, "in_app": {}})
            since = f"IF(N($D${ar})=0,N({S}$AC$7),$D${ar})"
            for m in range(1, 13):
                mm = f"{numbers['year']}-{m:02d}"
                d = month_date(m)
                end = f"EOMONTH({d},0)"
                value = (f'IF($B${ar}="NTD",$C${ar}*{S}$AC$16,$C${ar})'
                         f'+SUMIFS({used("O")},{used("H")},$A${ar},{used("T")},">="&MAX(1,{since}),{used("T")},"<="&{end})'
                         f'+SUMIFS({used("O")},{used("H")},$A${ar},{used("T")},"✓",{used("A")},">="&{since},{used("A")},"<="&{end})'
                         f'+SUMIFS({used("O")},{used("H")},$A${ar},{used("T")},0,{used("A")},">="&{since},{used("A")},"<="&{end})'
                         f'+{me["in_app"].get(mm) or 0}'
                         f'-SUMIFS({pay_rows.format("X")},{pay_rows.format("Y")},$A${ar},{pay_rows.format("W")},">="&{since},{pay_rows.format("W")},"<="&{end})'
                         f'-SUMIFS({xref("G")},{xref("E")},$A${ar},{xref("A")},">="&{since},{xref("A")},"<="&{end})')
                f = (f'IF(OR({d}>TODAY(),{end}<{since}),"",IF($B${ar}="NTD",IF(N({S}$AC$16)=0,0,({value})/{S}$AC$16),{value}))')
                cached = me["balances"].get(mm)
                style = s_ntd if a["currency"] == "NTD" else s_money
                if cached is None:
                    g.formula(f"{col(m + 1)}{r}", f, "", style, text=True)
                else:
                    g.formula(f"{col(m + 1)}{r}", f, cached, style)
        r += 1
        g.text(f"A{r}", tx["month_end_app"], s_app)

    # 2. per month
    r += 2
    band(r, tx["s_month"], s_section, 22)
    r += 1
    g.text(f"A{r}", tx["line"], s_head_l)
    for m in range(1, 13):
        g.text(f"{col(m + 1)}{r}", tx["months"][m - 1], s_head)
    g.text(f"N{r}", tx["total"], s_head)
    table = numbers["year_money"]["table"]
    months = numbers["year_money"]["months"]
    ex = numbers.get("expenses") or {"spent": {mm: 0 for mm in months}, "net": {mm: table[mm]["kept"] for mm in months},
                                     "total": 0, "net_total": 0, "categories": []}
    # the income statement first (revenue − tutor fees = gross profit − operating expenses = net income), then the
    # operating figures, like the app's Finance → Overview
    lines = ["billed", "pay", "bonus", "kept", "expenses", "net", "sub", "sessions", "tutors", "students",
             "salaries_paid", "still_to_pay", "received", "owed"]
    kept_row = exp_row = None
    for key in lines:
        r += 1
        if key == "sub":
            g.text(f"A{r}", tx["s_operations"], s_head_l)
            for c in range(2, 15):
                g.blank(f"{col(c)}{r}", s_head_l)
            continue
        if key == "kept":
            kept_row = r
        if key == "expenses":
            exp_row = r
        bold = key in ("kept", "net")
        label = tx["expenses"] if key == "expenses" else tx["net_income"] if key == "net" else tx["lines"][key]
        g.text(f"A{r}", label, s_tot_l if key == "net" else (s_label_b if bold else s_label))
        style = s_count if key in COUNTS else (s_tot_m if key == "net" else s_money_b if bold else s_money)
        for m in range(1, 13):
            ref = f"{col(m + 1)}{r}"
            mm = months[m - 1]
            d = month_date(m)
            if key == "expenses":
                g.formula(ref, f'SUMIFS({xref("G")},{xref("A")},">="&{d},{xref("A")},"<"&EDATE({d},1))',
                          ex["spent"][mm], style)
                continue
            if key == "net":
                g.formula(ref, f"{col(m + 1)}{kept_row}-{col(m + 1)}{exp_row}", ex["net"][mm], style)
                continue
            cached = table[mm][key] if key in MONTH_LINES else numbers[key][mm]
            if key in MONTH_LINES and has_block:
                g.formula(ref, f"{R}{col(33 + m)}{RECORDS_ROW[key]}", cached, style)
            elif key == "received":
                # T = the day received, or ✓ (no day typed: counted in the lesson's month). The owner's RECORDS T
                # shows 0 instead of ✓ when no day is typed (checked in Excel, 27 Nov 2026), so 0 counts as ✓ too.
                g.formula(ref, f'SUMIFS({used("O")},{used("T")},">="&{d},{used("T")},"<"&EDATE({d},1))'
                               f'+SUMIFS({used("O")},{used("T")},"✓",{used("J")},{d})'
                               f'+SUMIFS({used("O")},{used("T")},0,{used("J")},{d})', cached, style)
            elif key == "owed":
                g.formula(ref, f'SUM(IF(({used("J")}={d})*({used("T")}="")*({used("A")}>={S}$AC$7)'
                               f'*({used("C")}<>"")*({used("D")}<>"Bonus"),'
                               f'IF(ISNUMBER({used("O")}),{used("O")},0),0))', cached, style, array=True)
            else:
                g.num(ref, cached, style)
        if key in ("tutors", "students"):
            g.num(f"N{r}", numbers["year_money"]["total"][key], s_count)      # counted once over the year
        else:
            if key == "expenses":
                total = ex["total"]
            elif key == "net":
                total = ex["net_total"]
            else:
                total = sum((table[mm][key] if key in MONTH_LINES else numbers[key][mm]) for mm in months)
            g.formula(f"N{r}", f"SUM(B{r}:M{r})", total,
                      s_count if key in COUNTS else (s_tot_m if key == "net" else s_money_b))

    # 3. per subject
    r += 2
    band(r, tx["s_subject"], s_section, 22)
    r += 1
    g.text(f"A{r}", tx["subject"], s_head_l)
    for m in range(1, 13):
        g.text(f"{col(m + 1)}{r}", tx["months"][m - 1], s_head)
    g.text(f"N{r}", tx["total"], s_head)
    first_subject = r + 1
    for name, s in numbers["year_money"]["subjects"]:
        r += 1
        g.text(f"A{r}", name, s_label)
        crit = '""' if name == "—" else f"$A{r}"         # "—" = no subject: an empty RECORDS K
        for m in range(1, 13):
            g.formula(f"{col(m + 1)}{r}", f'SUMIFS({used("O")},{used("K")},{crit},{used("J")},{month_date(m)})',
                      s[months[m - 1]], s_money)
        g.formula(f"N{r}", f"SUM(B{r}:M{r})", s["total"], s_money_b)
    r += 1
    g.text(f"A{r}", tx["total"], s_tot_l)
    for c in range(2, 15):
        letter = col(c)
        cached = sum((s[months[c - 2]] if c < 14 else s["total"]) for _, s in numbers["year_money"]["subjects"])
        g.formula(f"{letter}{r}", f"SUM({letter}{first_subject}:{letter}{r - 1})" if r > first_subject else "0",
                  cached, s_tot_m)

    # 4. per student (the year)
    r += 2
    band(r, tx["s_student"].format(year=year), s_section, 22)
    r += 1
    for c, h in zip("ABCDE", (tx["student"], tx["sessions"], tx["lines"]["billed"], tx["paid"], tx["owed"])):
        g.text(f"{c}{r}", h, s_head_l if c == "A" else s_head)
    first_student = r + 1
    for p in numbers["students"]:
        r += 1
        g.text(f"A{r}", p["name"], s_label)
        # 0.15: a person's lesson rows may also read "Full name (nickname)" (student_names): they count too
        mine = f'(({used("C")}=$A{r})+(LEFT({used("C")},LEN($A{r})+2)=$A{r}&" (")>0)'
        g.formula(f"B{r}", f'SUMIFS({used("L")},{used("C")},$A{r})+SUMIFS({used("L")},{used("C")},$A{r}&" (*")',
                  p["sessions"], s_count)
        g.formula(f"C{r}", f'SUMIFS({used("O")},{used("C")},$A{r})+SUMIFS({used("O")},{used("C")},$A{r}&" (*")',
                  p["billed"], s_money)
        g.formula(f"D{r}", f'SUM(IF({mine}*({used("T")}<>""),'
                           f'IF(ISNUMBER({used("O")}),{used("O")},0),0))', p["paid"], s_money, array=True)
        g.formula(f"E{r}", f'MAX(0,SUM(IF({mine}*({used("T")}="")*({used("A")}>={S}$AC$7),'
                           f'IF(ISNUMBER({used("O")}),{used("O")},0),0)))', p["owed"], s_money, array=True)
    r += 1
    g.text(f"A{r}", tx["total"], s_tot_l)
    for c, k in zip("BCDE", ("sessions", "billed", "paid", "owed")):
        cached = sum(p[k] for p in numbers["students"])
        g.formula(f"{c}{r}", f"SUM({c}{first_student}:{c}{r - 1})" if r > first_student else "0", cached,
                  s_tot_c if k == "sessions" else s_tot_m)

    # 5. receivables (the app, on that day), with each lesson's age in days
    r += 2
    band(r, tx["s_owing"].format(day=made), s_section, 22)
    r += 1
    for c, h in zip("ABCDEF", (tx["student"], tx["lesson_day"], tx["subject"], tx["tutor"], tx["amount"], tx["age"])):
        g.text(f"{c}{r}", h, s_head_l if c in "ACD" else s_head)
    if not numbers["owing"]:
        r += 1
        g.text(f"A{r}", tx["nobody"], s_app)
    made_serial = serial(numbers.get("today") or date.today().isoformat())
    for p in numbers["owing"]:
        for x in p["lessons"]:
            r += 1
            g.text(f"A{r}", p["name"], s_label)
            g.num(f"B{r}", x["serial"], s_day)
            g.text(f"C{r}", x["subject"] or "", s_label)
            g.text(f"D{r}", x["tutor"] or "", s_label)
            g.num(f"E{r}", x["value"], s_money)
            g.num(f"F{r}", made_serial - x["serial"], s_count)
        r += 1
        g.text(f"A{r}", tx["owes_total"].format(name=p["name"]), s_label_b)
        for c in "BCDF":
            g.blank(f"{c}{r}", s_label)
        g.num(f"E{r}", p["amount"], s_money_b)
    r += 1
    g.text(f"A{r}", tx["total"], s_tot_l)
    for c in "BCDF":
        g.blank(f"{c}{r}", s_tot_blank)
    g.num(f"E{r}", sum(p["amount"] for p in numbers["owing"]), s_tot_m)

    # 6. operating expenses by category: formulas on the typed sheet CAPY EXPENSES (Amount IDR in G, date in A)
    r += 2
    band(r, tx["s_expenses"], s_section, 22)
    r += 1
    g.text(f"A{r}", tx["per_category"], s_head_l)
    for m in range(1, 13):
        g.text(f"{col(m + 1)}{r}", tx["months"][m - 1], s_head)
    g.text(f"N{r}", tx["total"], s_head)
    first_cat = r + 1
    if not ex["categories"]:
        r += 1
        g.text(f"A{r}", tx["no_expenses"], s_app)
    for name, c in ex["categories"]:
        r += 1
        g.text(f"A{r}", name, s_label)
        for m in range(1, 13):
            d = month_date(m)
            g.formula(f"{col(m + 1)}{r}", f'SUMIFS({xref("G")},{xref("B")},$A{r},{xref("A")},">="&{d},'
                                          f'{xref("A")},"<"&EDATE({d},1))', c[months[m - 1]], s_money)
        g.formula(f"N{r}", f"SUM(B{r}:M{r})", c["total"], s_money_b)
    if ex["categories"]:
        r += 1
        g.text(f"A{r}", tx["total"], s_tot_l)
        for c in range(2, 15):
            letter = col(c)
            cached = sum((cat[months[c - 2]] if c < 14 else cat["total"]) for _, cat in ex["categories"])
            g.formula(f"{letter}{r}", f"SUM({letter}{first_cat}:{letter}{r - 1})", cached, s_tot_m)

    # 7. from the app (that day): prepaid, unpaid no-shows, payment reminders and the payment rule
    r += 2
    band(r, tx["s_app"].format(day=made), s_section, 22)
    r += 1
    g.text(f"A{r}", tx["ahead"], s_app)
    g.num(f"B{r}", numbers["ahead_n"], s_count)
    g.num(f"C{r}", numbers["ahead"], s_money)
    r += 1
    g.text(f"A{r}", tx["noshow"], s_app)
    g.num(f"B{r}", numbers["noshow"], s_count)
    r += 2
    for c, h in zip("ABCD", (tx["s_reminders"], tx["reminders_n"], tx["last_stage"], tx["last_day"])):
        g.text(f"{c}{r}", h, s_head_l if c == "A" else s_head)
    if not numbers.get("reminders"):
        r += 1
        g.text(f"A{r}", tx["no_reminders"], s_app)
    for x in numbers.get("reminders", []):
        r += 1
        g.text(f"A{r}", x["name"], s_label)
        g.num(f"B{r}", x["count"], s_count)
        g.text(f"C{r}", tx["stages"].get(x["stage"], x["stage"]), s_label)
        g.num(f"D{r}", serial(x["last"]), s_day)
    r += 1
    g.text(f"A{r}", tx["overdue"].format(n=len(numbers.get("overdue", []))), s_label_b)
    for x in numbers.get("overdue", []):
        r += 1
        g.text(f"A{r}", x["name"], s_label)
        g.text(f"B{r}", tx["days_late"].format(n=x["days"]), s_label)
    last = r

    widths = {1: 54, 14: 16}                      # column A: the longest line name fits
    cols = "".join(f'<col min="{c}" max="{c}" width="{widths.get(c, 14)}" customWidth="1"/>' for c in range(1, 15))
    merges = "".join(f'<mergeCell ref="{m}"/>' for m in g.merges)
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           f'<sheetPr><tabColor rgb="FF{dark}"/><pageSetUpPr fitToPage="1"/></sheetPr>'
           f'<dimension ref="A1:{LAST_COL}{last}"/>'
           '<sheetViews><sheetView showGridLines="0" workbookViewId="0">'
           '<pane xSplit="1" topLeftCell="B1" activePane="topRight" state="frozen"/></sheetView></sheetViews>'
           '<sheetFormatPr defaultRowHeight="15"/>'
           f'<cols>{cols}</cols><sheetData>{g.xml()}</sheetData>'
           f'<mergeCells count="{len(g.merges)}">{merges}</mergeCells>'
           '<printOptions horizontalCentered="1"/>'
           '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.2" footer="0.2"/>'
           '<pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/>'
           '</worksheet>')
    return xml, st.xml, last


# ---------------------------------------------------------------- putting it into the workbook

WS_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
WS_CT = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"


def place(names: set, workbook: str, rels: str, types: str, existing: str | None,
          sheet: str = SHEET) -> tuple[str, str, str, str]:
    """The part of an app sheet (the existing one in a copy of a copy, else a new one) and the workbook, its
    relationships and the content types with the sheet in them. -> (part, workbook, rels, types)."""
    if existing:
        return existing, workbook, rels, types
    n = 1 + max([int(x) for x in re.findall(r"xl/worksheets/sheet(\d+)\.xml", " ".join(names))] or [0])
    part = f"xl/worksheets/sheet{n}.xml"
    rid = 1 + max([int(x) for x in re.findall(r'Id="rId(\d+)"', rels)] or [0])
    sheet_id = 1 + max([int(x) for x in re.findall(r'<sheet [^>]*sheetId="(\d+)"', workbook)] or [0])
    workbook = workbook.replace("</sheets>", f'<sheet name="{sheet}" sheetId="{sheet_id}" r:id="rId{rid}"/></sheets>', 1)
    rels = rels.replace("</Relationships>", f'<Relationship Id="rId{rid}" Type="{WS_TYPE}" '
                                            f'Target="worksheets/sheet{n}.xml"/></Relationships>', 1)
    types = types.replace("</Types>", f'<Override PartName="/{part}" ContentType="{WS_CT}"/></Types>', 1)
    return part, workbook, rels, types


def has_records_block(records_xml: str | None, strings: list[str]) -> bool:
    """RECORDS has the block "PER MONTH" (AG114 'Students paid ...') and the accounts (AG125 'Account')."""
    if not records_xml:
        return False
    from .excel_export import Sheet, text_of
    sheet = Sheet(records_xml)
    a, b = text_of(sheet.cell("AG114"), strings) or "", text_of(sheet.cell("AG125"), strings) or ""
    return a.casefold().startswith("students paid") and b.casefold().startswith("account")


def serial(iso_day: str) -> int:
    return (date.fromisoformat(iso_day) - date(1899, 12, 30)).days
