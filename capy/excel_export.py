"""The updated Excel copy (owner, 26 Nov 2026): the app's data written back into a COPY of the owner's CapyCourse
workbook, so the Excel is never left behind. Scope ends at the copy in excel/exports/; linking it to the real
OneDrive file belongs to Financial Plan Automation.

Safety (guideline lesson: a library re-save dropped charts / dropdowns):
- the source in excel/source/ is never written; the copy is a new file;
- the file is edited from the inside: only the cells written change; every other part of the file is copied byte
  for byte; nothing is re-saved with openpyxl (openpyxl is used for READING only);
- only TYPED (blue) columns are written (docs/studies/CAPYCOURSE_EXCEL_STUDY.md), never an automatic column,
  except "Entered by" in a lesson row, which the bot also overwrites ("App · <tutor>", improvement E2);
- the calculation chain is removed and Excel is told to recalculate everything when the copy is opened.

What is written: Setup Teachers (A, B, D-J), Teacher courses (AQ:AR), Students (P:W, one row per course; "Break"
for on break, E1, which is added to that dropdown), Course rates (AK:AN), Settings (AC6-AC10); CAPYCOURSE LESSONS:
each lesson reported Present goes into its tutor's area after the existing rows, its Note says "App #<number>" (E3),
so it is never written twice. Contact details are never written (E4)."""
import glob
import os
import posixpath
import re
import zipfile
from datetime import date, datetime

from .setup_layout import SALARY_FIRST, SALARY_LAST, col_letter, salary_columns

SETUP, LESSONS, RECORDS, SLIP = "CAPYCOURSE SETUP", "CAPYCOURSE LESSONS", "CAPYCOURSE RECORDS", "CAPYCOURSE SLIP"
AREAS, AREA_WIDTH, FIRST, LAST = 30, 14, 6, 1505
PAY_FIRST, PAY_LAST = 6, 1005                            # RECORDS salary payments U:Z (+ AE Entered by)
EPOCH = date(1899, 12, 30)
APP_NOTE = re.compile(r"App #(\d+)")
APP_PAY = re.compile(r"^App · .* · pay #(\d+)$")         # a bonus / correction written by the app (Entered by)
APP_SALARY = re.compile(r"^App · .* · salary #(\d+)$")   # a salary payment written by the app (RECORDS AE)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# lesson-area fields (bot/course.py): 0 date, 1 student, 2 kind, 3 sessions, 4 price, 5 teacher's pay (typed),
# 6 paid into, 7 note, 8 pay (auto), 9 check (auto), 10 Entered by, 11 Received ✓, 12 Received on
F_DATE, F_STUDENT, F_KIND, F_SESSIONS, F_PRICE, F_PAY, F_PAID_INTO, F_NOTE, F_ENTERED, F_RECEIVED, F_RECEIVED_ON = \
    0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12


# ---------------------------------------------------------------- small helpers

def col_name(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def col_number(c: str) -> int:
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n


def area_col(slot: int, field: int) -> str:
    return col_name(2 + slot * AREA_WIDTH + field)


def serial(iso_day: str | None):
    return (date.fromisoformat(iso_day) - EPOCH).days if iso_day else None


def norm(v):
    """A cell value as plain text for comparing ('' for empty, numbers without .0, dates as serial numbers)."""
    if v is None:
        return ""
    if isinstance(v, datetime):
        v = (v.date() - EPOCH).days
    elif isinstance(v, date):
        v = (v - EPOCH).days
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def newest(folder: str, pattern: str = "*.xlsx") -> str | None:
    found = sorted(glob.glob(os.path.join(folder, pattern)), key=os.path.getmtime)
    return found[-1] if found else None


FORMULA_REF = re.compile(r"(?<![A-Za-z0-9_.])(\$?)([A-Z]{1,3})(\$?)([0-9]+)(?![0-9A-Za-z_(])")


def shift_formula(text: str, drow: int, dcol: int) -> str:
    """A formula moved by drow rows and dcol columns, like Excel's own copy: relative references move, $ ones stay;
    text in quotes is left alone."""
    parts = re.split(r'("[^"]*"|&quot;.*?&quot;)', text)
    for i in range(0, len(parts), 2):
        parts[i] = FORMULA_REF.sub(lambda m: (m.group(1) + (m.group(2) if m.group(1) else
                                                            col_name(col_number(m.group(2)) + dcol))
                                              + m.group(3) + (m.group(4) if m.group(3) else str(int(m.group(4)) + drow))),
                                   parts[i])
    return "".join(parts)


SHARED_F = re.compile(r'<f\b([^>]*\bt="shared"[^>]*?)(/>|>)')


def _attr(attrs: str, name: str) -> str | None:
    m = re.search(rf'\b{name}="([^"]*)"', attrs)
    return m.group(1) if m else None


def shared_orphans(xml: str) -> int:
    """Cells of a shared formula group whose source cell is gone (Excel then refuses the whole file). The attributes
    may come in any order (si before ref in some of the owner's cells)."""
    tags = [m.group(1) for m in SHARED_F.finditer(xml)]
    masters = {_attr(a, "si") for a in tags if _attr(a, "ref")}
    return sum(1 for a in tags if not _attr(a, "ref") and _attr(a, "si") not in masters)


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# ---------------------------------------------------------------- one worksheet's XML, edited cell by cell

ROW = re.compile(r'<row r="(\d+)"([^>]*?)(/>|>(.*?)</row>)', re.S)


class Sheet:
    def __init__(self, xml: str):
        m = re.search(r"<sheetData>(.*)</sheetData>", xml, re.S)
        if not m:
            raise ValueError("no sheetData")
        self.head, self.tail = xml[:m.start(1)], xml[m.end(1):]
        body = m.group(1)
        self.rows: dict[int, list] = {}
        for r in ROW.finditer(body):
            self.rows[int(r.group(1))] = [r.group(2), r.group(4) if r.group(3) != "/>" else None]
        if len(self.rows) != body.count("<row "):             # a row we can't read: stop rather than lose it
            raise ValueError("unexpected row layout")
        self.changed: set[int] = set()

    def _cell(self, inner: str, ref: str):
        return re.search(rf'<c r="{ref}"(?P<a>[^>]*?)(?:/>|>(?P<i>.*?)</c>)', inner, re.S)

    def _style_above(self, col: str, rown: int) -> str:
        for n in range(rown - 1, max(rown - 50, 0), -1):
            row = self.rows.get(n)
            if row and row[1]:
                m = self._cell(row[1], f"{col}{n}")
                if m:
                    s = re.search(r'\ss="(\d+)"', m.group("a"))
                    return f' s="{s.group(1)}"' if s else ""
        return ""

    def style_of(self, ref: str) -> str:
        """The style (look) of an existing cell, to give a new cell the same look (e.g. a typed header)."""
        col, rown = re.match(r"([A-Z]+)(\d+)", ref).groups()
        row = self.rows.get(int(rown))
        m = self._cell(row[1] or "", ref) if row else None
        s = re.search(r'\ss="(\d+)"', m.group("a")) if m else None
        return f' s="{s.group(1)}"' if s else ""

    def cell(self, ref: str) -> tuple[str, str] | None:
        """(attributes, inner XML) of a cell, or None."""
        rown = int(re.match(r"[A-Z]+(\d+)", ref).group(1))
        row = self.rows.get(rown)
        m = self._cell(row[1] or "", ref) if row else None
        return (m.group("a"), m.group("i") or "") if m else None

    def set_formula(self, ref: str, formula: str, cached: str):
        """A cell becomes a text formula (e.g. a slip label that follows the language cell). `formula` is the
        formula's XML text (& < > already escaped); the cached text shows until Excel recalculates on opening."""
        self.set(ref, None, allow_formula=True, _new=lambda style: (
            f'<c r="{ref}"{style} t="str"><f>{formula}</f><v>{esc(cached)}</v></c>'))

    def edit_formula(self, ref: str, change) -> bool:
        """Change the formula text of an existing formula cell with change(text) -> text (attributes, array
        settings and the cached value stay). Returns False when the cell has no formula."""
        rown = int(re.match(r"[A-Z]+(\d+)", ref).group(1))
        row = self.rows.get(rown)
        m = self._cell(row[1] or "", ref) if row else None
        f = re.search(r"(<f[^>]*>)(.*?)(</f>)", m.group("i") or "", re.S) if m else None
        if not f:
            return False
        new_text = change(f.group(2))
        if new_text == f.group(2):
            return True
        inner = m.group("i")
        inner = inner[:f.start(2)] + new_text + inner[f.end(2):]
        whole = f'<c r="{ref}"{m.group("a")}>{inner}</c>'
        row[1] = row[1][:m.start()] + whole + row[1][m.end():]
        self.changed.add(rown)
        return True

    def unshare(self, ref: str):
        """The cell holds the formula of a SHARED formula group (Excel keeps one formula for a whole column, e.g.
        LESSONS "Entered by", RECORDS T): before it is overwritten, every other cell of the group gets its own copy
        of the formula (shifted to its place), so no cell loses its formula. Found in Excel itself, 27 Nov 2026: a
        copy whose shared formula lost its source cell does not open at all."""
        rown = int(re.match(r"[A-Z]+(\d+)", ref).group(1))
        row = self.rows.get(rown)
        m = self._cell(row[1] or "", ref) if row else None
        f = re.search(r'<f\b([^>]*\bt="shared"[^>]*)>(.*?)</f>', (m.group("i") or "") if m else "", re.S)
        rng = _attr(f.group(1), "ref") if f else None
        if not rng:
            return                                     # not the source of a group: nothing else depends on it
        si, text = _attr(f.group(1), "si"), f.group(2)
        g = re.match(r"([A-Z]+)(\d+)(?::[A-Z]+(\d+))?$", rng)
        c0, r0, r1 = g.group(1), int(g.group(2)), int(g.group(3) or g.group(2))
        # one cell only: the text before its <f> may not reach into the next cell
        dep = re.compile(rf'<c r="([A-Z]+)(\d+)"([^>/]*)>((?:(?!</c>|<c ).)*?)<f\b(?=[^>]*\bt="shared")'
                         rf'(?![^>]*\bref=)[^>]*\bsi="{si}"[^>]*?(?:/>|></f>)', re.S)
        for n in range(r0, r1 + 1):
            cells = self.rows.get(n)
            if not cells or not cells[1] or f'si="{si}"' not in cells[1]:
                continue
            new = dep.sub(lambda d: (f'<c r="{d.group(1)}{d.group(2)}"{d.group(3)}>{d.group(4)}<f>'
                                     f'{shift_formula(text, int(d.group(2)) - r0, col_number(d.group(1)) - col_number(c0))}'
                                     f'</f>'), cells[1])
            if new != cells[1]:
                cells[1] = new
                self.changed.add(n)

    def set(self, ref: str, value, allow_formula: bool = False, style: str | None = None, _new=None):
        col, rown = re.match(r"([A-Z]+)(\d+)", ref).groups()
        rown = int(rown)
        row = self.rows.setdefault(rown, ["", ""])
        if allow_formula and 't="shared"' in (row[1] or ""):
            self.unshare(ref)                          # its group keeps its formulas
        inner = row[1] or ""
        m = self._cell(inner, ref)
        if m:
            if "<f" in (m.group("i") or "") and not allow_formula:
                raise ValueError(f"{ref} holds a formula")
            s = re.search(r'\ss="(\d+)"', m.group("a"))
            style = style if style is not None else (f' s="{s.group(1)}"' if s else "")
        elif style is None:
            style = self._style_above(col, rown)
        if _new:
            new = _new(style)
        elif value is None or value == "":
            new = f'<c r="{ref}"{style}/>'
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            new = f'<c r="{ref}"{style}><v>{int(value) if float(value).is_integer() else value}</v></c>'
        else:
            new = f'<c r="{ref}"{style} t="inlineStr"><is><t xml:space="preserve">{esc(str(value))}</t></is></c>'
        if m:
            inner = inner[:m.start()] + new + inner[m.end():]
        else:                                                  # keep the cells in column order
            pos = len(inner)
            for c in re.finditer(r'<c r="([A-Z]+)\d+"', inner):
                if col_number(c.group(1)) > col_number(col):
                    pos = c.start()
                    break
            inner = inner[:pos] + new + inner[pos:]
        row[0] = re.sub(r'\sspans="[^"]*"', "", row[0])         # an optional hint; wrong once cells are added
        row[1] = inner
        self.changed.add(rown)

    def xml(self) -> str:
        parts = []
        for n in sorted(self.rows):
            attrs, inner = self.rows[n]
            parts.append(f'<row r="{n}"{attrs}/>' if inner is None else f'<row r="{n}"{attrs}>{inner}</row>')
        return self.head + "".join(parts) + self.tail


# ---------------------------------------------------------------- the workbook's parts

def sheet_paths(z: zipfile.ZipFile) -> dict[str, str]:
    wb = z.read("xl/workbook.xml").decode("utf-8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    target = {}
    for rel in re.findall(r"<Relationship [^>]*/>", rels):
        rid, tgt = re.search(r'Id="([^"]+)"', rel), re.search(r'Target="([^"]+)"', rel)
        if rid and tgt:
            target[rid.group(1)] = tgt.group(1)
    out = {}
    for name, rid in re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb):
        t = target[rid].lstrip("/")
        out[name] = t if t.startswith("xl/") else "xl/" + t
    return out


def dropdown_count(xml: str) -> int:
    return xml.count("<dataValidation ") + xml.count("<x14:dataValidation ")


def formula_count(xml: str) -> int:
    return xml.count("<f>") + xml.count("<f ")


# ---------------------------------------------------------------- what the app holds

REAL = "COALESCE({0}.is_practice, 0) = 0"            # practice (made-up) people never go into the Excel copy


def app_data(db, practice: bool = False, full_names: bool = False) -> dict:
    """What the app writes into the copy. practice: also the practice (made-up) data, for the practice copy the
    owner downloads to try the Excel (owner, 27 Nov 2026); the real copy (the default) never has it. full_names
    (0.15, a workbook with a Full name column): lesson rows name the student by the full name (owner, 29 Nov 2026)."""
    real = (lambda alias: "1 = 1") if practice else REAL.format
    tutors = db.all("SELECT t.*, u.name, u.active FROM tutors t JOIN users u ON u.id = t.user_id "
                    f"WHERE {real('u')} ORDER BY t.id")
    pairs = [(r["name"], r["subject"]) for r in db.all(
        "SELECT u.name, c.subject FROM tutor_courses c JOIN tutors t ON t.id = c.tutor_id "
        f"JOIN users u ON u.id = t.user_id WHERE {real('u')} ORDER BY c.id")]
    courses = db.all("SELECT s.*, COALESCE(NULLIF(s.nickname, ''), u.name) AS name, u.name AS person_name, "
                     "u.full_name, u.phone, u.line_id, tu.name AS tutor_name FROM students s "
                     "JOIN users u ON u.id = s.user_id LEFT JOIN tutors t ON t.id = s.tutor_id "
                     f"LEFT JOIN users tu ON tu.id = t.user_id WHERE {real('u')} ORDER BY s.id")
    accounts = db.all("SELECT * FROM payment_accounts WHERE active = 1 ORDER BY id")
    rates = db.all("SELECT * FROM course_rates ORDER BY id")
    from .brand import logo_bytes, logo_info
    from .edit import Brand, Settings, SlipLayout
    from .slip_layout import layout
    # a setting never saved: its starting value (as the app shows it)
    from .edit import PaySettings
    lay_values = SlipLayout().load(db)
    pay = PaySettings().load(db)
    settings = {**Settings().all_values(db), **Brand().load(db), **lay_values, "rule_days": pay["rule_days"],
                "payment_rule_text": RULE_WORDS.get(pay["payment_rule"], "Warn"),
                "reminder_stages_text": ", ".join(w for k, w in STAGE_WORDS.items() if pay.get(f"remind_{k}"))
                or "None"}
    info = logo_info(db)
    logo = {**info, "bytes": logo_bytes(db, info["id"])[0]} if info else None
    pay_records = db.all("SELECT p.*, u.name AS tutor_name FROM pay_records p JOIN tutors t ON t.id = p.tutor_id "
                         f"JOIN users u ON u.id = t.user_id WHERE p.source = 'app' AND {real('u')} ORDER BY p.id")
    # 0.15: how each course is written in the lesson rows (student_names: the full name, "Full name (nickname)"
    # when one full name has two courses with the same teacher; the nickname in a workbook without a Full name column)
    from .student_names import nickname_of, written_names
    labels = written_names(courses) if full_names else {c["id"]: nickname_of(c) for c in courses}
    for p_row in pay_records:                         # a bonus has no student; a correction names its course's student
        if p_row["student_name"] and p_row.get("student_id") in labels:
            p_row["student_name"] = labels[p_row["student_id"]]
    salary = db.all("SELECT s.*, u.name AS tutor_name FROM salary_payments s JOIN tutors t ON t.id = s.tutor_id "
                    f"JOIN users u ON u.id = t.user_id WHERE s.source = 'app' AND {real('u')} ORDER BY s.id")
    lessons = db.all(
        "SELECT l.*, u.name AS student_name, tu.name AS tutor_name, cu.name AS course_tutor_name, "
        "st.tutor_id AS course_tutor_id FROM lessons l JOIN students st ON st.id = l.student_id "
        "JOIN users u ON u.id = st.user_id LEFT JOIN tutors t ON t.id = l.tutor_id "
        "LEFT JOIN users tu ON tu.id = t.user_id LEFT JOIN tutors ct ON ct.id = st.tutor_id "
        "LEFT JOIN users cu ON cu.id = ct.user_id "
        "WHERE l.attendance = 'present' AND l.status != 'cancelled' AND l.tutor_id IS NOT NULL "
        f"AND {real('u')} AND {real('tu')} ORDER BY l.start_utc")
    for les in lessons:
        les["student_name"] = labels.get(les["student_id"], les["student_name"])
    # A lesson whose price the Excel cannot look up the usual way gets its price written in the row (the typed price
    # column, "blank = usual"), found when the copy was checked in Excel (27 Nov 2026): a substitute's lesson (Excel
    # looks for the substitute + student course, which does not exist). Since 0.13 an NTD course needs nothing: the
    # Excel converts it by the student's currency (Setup AA). The price is in the course's currency.
    from .money import current_rate
    from .tutor_pay import Rules
    rules = Rules.from_db(db, current_rate(db, fetch=False)["idr_per_ntd"])
    currency = {c["id"]: c["price_currency"] for c in db.all("SELECT id, price_currency FROM students")}
    for les in lessons:
        paid = les.get("pay_status") == "paid"
        into_ntd = paid and rules.is_ntd(les.get("paid_into"))
        sub = bool(les["course_tutor_id"]) and les["tutor_id"] != les["course_tutor_id"]
        ntd_course = currency.get(les["student_id"]) == "NTD"
        if les["price"] is None and sub:
            idr_price = rules.lesson(les)["price"]
            if idr_price is not None:                    # in the course's currency: the Excel converts it (AA)
                les["excel_price"] = (round(idr_price / rules.rate, 2) if ntd_course and rules.rate else idr_price)
    hours = db.all("SELECT h.*, u.name AS tutor_name FROM teaching_hours h JOIN tutors t ON t.id = h.tutor_id "
                   f"JOIN users u ON u.id = t.user_id WHERE COALESCE(h.removed, 0) = 0 AND {real('u')} "
                   "ORDER BY u.name, h.weekday, h.start_time, h.id")
    return {"tutors": tutors, "pairs": pairs, "courses": courses, "rates": rates, "settings": settings,
            "hours": hours, "practice": practice,
            "lessons": lessons, "accounts": accounts, "pay_records": pay_records, "salary": salary,
            "layout": layout(lay_values), "logo": logo}


ACCOUNT_COLS = ("AV", "AW", "AX", "AY", "AZ")             # Setup: the payment accounts block (typed)
ACCOUNT_HEAD = ("Payment account (as in BANK ACCOUNT)", "Bank", "Account number", "Account holder", "Currency")
# 0.10: Setup BB5:BF105, the tutors' teaching hours (typed; free slots and the weekly load come from them)
HOURS_COLS = ("BB", "BC", "BD", "BE", "BF")
HOURS_HEAD = ("Teacher (teaching hours)", "Day", "From", "Until", "Time zone")
HOURS_FIRST, HOURS_LAST = 6, 105
DAY_WORDS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
TZ_WORDS = {"+7": "GMT+7", "+8": "GMT+8"}
EXPENSES_SHEET = "CAPY EXPENSES"
# 0.10: Setup BH5:BJ25, each account's opening balance (in its own currency) and the date of that balance (typed)
OPENING_COLS = ("BH", "BI", "BJ")
OPENING_HEAD = ("Account (opening balance)", "Opening balance (account currency)", "Balance date")


def opening_cells(a: dict) -> tuple:
    return (a["name"], a.get("opening_balance"), serial(a.get("opening_date")))


def hours_cells(h: dict) -> tuple:
    return (h["tutor_name"], DAY_WORDS[h["weekday"]], h["start_time"], h["end_time"], TZ_WORDS.get(h["tz"], "GMT+7"))


def hours_from_cells(v: list) -> tuple | None:
    """A typed row of BB:BF -> (teacher, weekday, from, until, tz), or None when it is not a full row. Times may be
    Excel times (a fraction of a day, or a time) or text like 14:00."""
    from datetime import time as dtime
    from .schedule import parse_time
    teacher, day = norm(v[0]), norm(v[1]).casefold()
    wd = next((i for i, w in enumerate(DAY_WORDS) if w.casefold().startswith(day[:3])), None) if day else None

    def hhmm(x):
        if isinstance(x, dtime):
            return f"{x.hour:02d}:{x.minute:02d}"
        if isinstance(x, datetime):
            return f"{x.hour:02d}:{x.minute:02d}"
        if isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < 1:
            m = round(x * 24 * 60)
            return f"{m // 60 % 24:02d}:{m % 60:02d}"
        try:
            return parse_time(str(x)) if x not in (None, "") else None
        except ValueError:
            return None
    start, end = hhmm(v[2]), hhmm(v[3])
    if not (teacher and wd is not None and start and end):
        return None
    tz = "+8" if "8" in norm(v[4]) else "+7"
    return teacher, wd, start, end, tz


def account_cells(a: dict) -> dict:
    return dict(zip(ACCOUNT_COLS, (a["name"], a["bank"], a["account_number"], a["holder"], a["currency"])))


def teacher_cells(t: dict) -> dict:
    """Setup A:J (C is automatic) for one tutor. Yes / No columns compared by meaning, see `same()`."""
    return {"A": t["name"], "B": t["slip_name"], "D": "Yes" if t["active"] else "No",
            "E": "Yes" if t["admin_fee_free"] else "No", "F": t["bank"], "G": t["account_number"],
            "H": t["account_holder"], "I": serial(t["started_on"]), "J": t["note"]}


def setup_rows(courses: list[dict], cur: dict) -> dict[int, list[int]]:
    """{course id: its Setup row(s)}: the rows with the course's nickname (P) and tutor (Q). 0.17 (owner, 2 Dec 2026):
    when those rows hold different full names (two children with one nickname at one tutor), the course takes the
    row(s) with its own full name, else one not taken by another course. Rows that repeat each other (the same full
    name) all belong to the one course, so they stay alike. No row: a new course (added in a free row)."""
    from .student_names import text_key
    groups: dict[tuple, list[int]] = {}
    for r, v in cur["students"].items():
        if norm(v[0]):
            groups.setdefault((text_key(norm(v[0])), text_key(norm(v[1]))), []).append(r)
    full_of = lambda r: text_key((cur.get("people") or {}).get(r, {}).get("full_name"))
    out: dict[int, list[int]] = {}
    later = []
    taken: set[int] = set()
    for c in courses:
        rows = groups.get((text_key(c["name"]), text_key(c.get("tutor_name"))), [])
        if len({full_of(r) for r in rows}) <= 1:
            out[c["id"]] = rows
            continue
        mine = [r for r in rows if full_of(r) and full_of(r) == text_key(c.get("full_name"))]
        if mine:
            out[c["id"]] = mine
            taken.update(mine)
        else:
            later.append((c, rows))
    for c, rows in later:                                   # no row with its full name: one nobody else took
        left = [r for r in rows if r not in taken]
        out[c["id"]] = [left[0]] if left else []
        taken.update(out[c["id"]])
    return out


def student_cells(c: dict) -> dict:
    active = {"stopped": "No", "break": "Break"}.get(c["status"], "Yes")
    return {"P": c["name"], "Q": c["tutor_name"], "R": c["class_type"], "S": c["price"], "T": c["admin_fee"],
            "U": active, "V": c["subject"], "W": c["note"], "AA": c.get("price_currency") or "IDR"}


# 0.13 (owner, 28 Nov 2026): a student course's currency, typed in Setup AA (a dropdown IDR / NTD): the price (S) and
# admin fee (T) are in it. RECORDS M (price used) and N (admin fee) and the slip's "(NTD)" lines follow it; an empty
# AA keeps the old rule (NTD when the lesson was paid into the NTD account, Setup AC17).
CURRENCY_HEAD = "Currency of S and T (IDR / NTD)"
CURRENCY_VALIDATION = ('<dataValidation type="list" allowBlank="1" showInputMessage="1" showErrorMessage="1" '
                       'errorTitle="Currency" error="Choose IDR or NTD." promptTitle="Currency" '
                       'prompt="IDR or NTD: the currency of this student&apos;s price (S) and admin fee (T)." '
                       'sqref="AA6:AA505"><formula1>"IDR,NTD"</formula1></dataValidation>')
_R, _S = "'CAPYCOURSE RECORDS'!", "'CAPYCOURSE SETUP'!"
NTD_RULE = re.compile(r"IF\(\((?P<h>'CAPYCOURSE RECORDS'!\$H\$6:(?:INDEX\('CAPYCOURSE RECORDS'!\$H\$6:\$H\$\d+,"
                      r"'CAPYCOURSE SETUP'!\$AC\$12\)|\$H\$\d+))='CAPYCOURSE SETUP'!\$AC\$17\)\*"
                      r"\('CAPYCOURSE SETUP'!\$AC\$17&lt;&gt;\"\"\)\*ISNUMBER\('CAPYCOURSE SETUP'!\$AC\$16\),"
                      r"'CAPYCOURSE SETUP'!\$AC\$16,1\)")


def _currency_rule(m: re.Match) -> str:
    h = m.group("h")
    c, b = h.replace("$H$", "$C$"), h.replace("$H$", "$B$")
    return (f"IF(ISNUMBER({_S}$AC$16)*_xlfn.LET(_xlpm.cu,_xlfn.XLOOKUP({c}&amp;\"|\"&amp;{b},"
            f"{_S}$P$6:$P$505&amp;\"|\"&amp;{_S}$Q$6:$Q$505,{_S}$AA$6:$AA$505&amp;\"\",\"\"),"
            f"IF(_xlpm.cu=\"NTD\",1,IF(_xlpm.cu=\"IDR\",0,({h}={_S}$AC$17)*({_S}$AC$17&lt;&gt;\"\")))),"
            f"{_S}$AC$16,1)")


def currency_formulas(xml: str) -> tuple[str, int]:
    """The NTD rule in RECORDS M / N and the slip, with the student's currency first (Setup AA). -> (xml, changed)."""
    return NTD_RULE.subn(_currency_rule, xml)


def follows_currency(xml: str, layout=None) -> int:
    """How many formulas already use the students' currency (Setup AA, moved by the layout)."""
    c = layout.c("AA") if layout else "AA"
    return xml.count(f"{_S}${c}$6:${c}$505")


def lesson_cells(les: dict) -> dict:
    """The typed fields of one lesson row (by field number). Kind 'Lesson'; sessions only when not 1 (Excel: blank
    = 1); price only when this lesson has its own; the note carries the App number (and a substitute)."""
    note = f"App #{les['id']}"
    if les["course_tutor_id"] and les["tutor_id"] != les["course_tutor_id"]:
        note += f" · substitute for {les['course_tutor_name']}"
    paid = les.get("pay_status") == "paid"
    return {F_DATE: serial(les["day"]), F_STUDENT: les["student_name"], F_KIND: "Lesson",
            F_SESSIONS: les["sessions"] if (les["sessions"] or 1) != 1 else None,
            F_PRICE: les.get("excel_price", les["price"]),
            F_PAID_INTO: les.get("paid_into") if paid else None, F_NOTE: note, F_ENTERED: f"App · {les['tutor_name']}",
            F_RECEIVED: "✓" if paid else None, F_RECEIVED_ON: serial(les.get("paid_at")) if paid else None}


# filled in later on a lesson already in the copy (once it is paid); never cleared by the app
UPDATED_LATER = (F_PAID_INTO, F_RECEIVED, F_RECEIVED_ON)


def pay_record_cells(p: dict) -> dict:
    """A bonus / correction typed in the app, as a row of its tutor's area. The note stays the owner's own words (the
    slip shows it); the app's mark goes into Entered by."""
    return {F_DATE: serial(p["day"]), F_STUDENT: p["student_name"], F_KIND: p["kind"], F_SESSIONS: p["sessions"],
            F_PRICE: p["price"], F_PAY: p["pay"], F_NOTE: p["note"],
            F_ENTERED: f"App · {p['created_by'] or 'admin'} · pay #{p['id']}"}


PAY_RECORD_TYPED = (F_DATE, F_STUDENT, F_KIND, F_SESSIONS, F_PRICE, F_PAY, F_NOTE)
SALARY_COLS = ("U", "V", "W", "X", "Y", "Z")


def salary_cells(s: dict, month_names: list[str]) -> dict:
    """RECORDS U:Z (+ AE) of one salary payment typed in the app."""
    return {"U": s["tutor_name"], "V": month_names[int(s["month"][5:7]) - 1], "W": serial(s["paid_on"]),
            "X": s["amount"], "Y": s["paid_from"], "Z": s["note"],
            "AE": f"App · {s['created_by'] or 'admin'} · salary #{s['id']}"}


# ---------------------------------------------------------------- the slip in two languages (owner, 27 Nov 2026)
# H7 of the SLIP chooses the language ("Bahasa Indonesia" / "English"); every printed text follows it. Plain IF
# formulas, not Excel's TRANSLATE: exact words (the same as the app's slip), and it works offline.
LANG_REF, LANG_ID, LANG_EN = "H7", "Bahasa Indonesia", "English"
IS_EN = '$H$7="English"'
SLIP_LABELS = {                       # cells that hold plain text in the original slip: (Indonesian, English)
    "B2": ("SLIP GAJI TUTOR", "TUTOR SALARY SLIP"), "B8": ("Nama Tutor", "Tutor"), "D8": ("Periode", "Period"),
    "B11": ("Kursus", "Course"), "D11": ("Status Pembayaran", "Payment status"), "B14": ("No", "No."),
    "C14": ("Nama Kelas", "Class"), "D14": ("Jumlah Sesi", "Sessions"), "E14": ("Fee per Sesi", "Fee per session"),
    "F14": ("Total Fee", "Total fee"), "C40": ("Total Sesi", "Total sessions"),
    "E40": ("Total Pendapatan (Rp)", "Total income (Rp)"), "E41": ("Total Pendapatan (NTD)", "Total income (NTD)"),
    "B42": ("Nama Rekening", "Account holder"), "D42": ("Bank", "Bank"), "F42": ("Nomor Rekening", "Account number"),
    "E45": ("Hormat kami,", "Kind regards,")}
_MONTHS_ID = ("Januari", "Februari", "Maret", "Mei", "Juni", "Juli", "Agustus", "Oktober", "Desember")
_MONTHS_EN = ("January", "February", "March", "May", "June", "July", "August", "October", "December")
SLIP_SWAPS = {                        # texts inside the slip's formulas: (Indonesian, English)
    "B4": [("REKAP FEE KURSUS", "COURSE FEE SUMMARY"), ("Inggris", "English"), ("Jepang", "Japanese")],
    "B5": [("No. Slip: CC-", "Slip no.: CC-")],
    "B9": [("Pilih tutor di H3", "Choose the tutor in H3")],
    "D9": [("Pilih bulan di H4", "Choose the month in H4")] + list(zip(_MONTHS_ID, _MONTHS_EN)),
    "B12": [("Beberapa kursus", "Several courses"), ("Inggris", "English"), ("Jepang", "Japanese")],
    "D12": [("Belum dibayar", "Not paid yet"), ("LUNAS", "PAID"), ("Dibayar Rp ", "Paid Rp "),
            (" dari Rp ", " of Rp "), ("Mei", "May"), ("Agu", "Aug"), ("Okt", "Oct"), ("Des", "Dec")],
    "B15": [("Belum ada kelas tercatat untuk bulan ini", "No classes recorded for this month yet"),
            ("Penyesuaian", "Correction")]}
SLIP_FOOTER = ("B52", "'CAPYCOURSE SETUP'!$AC$9&amp;\"\"",
               "IF($H$7=\"English\",'CAPYCOURSE SETUP'!$AC$18,'CAPYCOURSE SETUP'!$AC$9)&amp;\"\"")
SLIP_HELP = ("H6", "H3 = teacher, H4 = month (this file's year), H7 = language (Bahasa Indonesia / English). "
                   "Print: File → Print, A4, one page.")
LANG_VALIDATION = ('<dataValidation type="list" allowBlank="1" showInputMessage="1" showErrorMessage="1" '
                   'errorTitle="Language" error="Choose Bahasa Indonesia or English." promptTitle="Language" '
                   'prompt="The language of the slip." sqref="H7"><formula1>"Bahasa Indonesia,English"</formula1>'
                   '</dataValidation>')


def swap(text: str, pairs) -> str:
    """Each "Indonesian" text literal becomes IF($H$7="English","English text","Indonesian text")."""
    for ind, eng in pairs:
        text = text.replace(f'"{ind}"', f'IF({IS_EN},"{eng}","{ind}")')
    return text


def add_language(slip: Sheet, strings: list[str], report: dict):
    """The SLIP sheet in two languages (once; a copy that already has it is left as it is)."""
    cur = slip.cell(LANG_REF)
    now = text_of(cur, strings) if cur else ""          # a copy saved in Excel keeps the text in shared strings
    if cur and ("Bahasa" in now or "English" in now or "Bahasa" in cur[1] or "English" in cur[1]):
        return
    style = (re.search(r'\ss="(\d+)"', (slip.cell("H3") or ("", ""))[0]) or [None, None])[1]
    slip.set(LANG_REF, LANG_ID, style=f' s="{style}"' if style else None)
    slip.set(SLIP_HELP[0], SLIP_HELP[1])
    done = 0
    for ref, (ind, eng) in SLIP_LABELS.items():
        if text_of(slip.cell(ref), strings) == ind:
            slip.set_formula(ref, f'IF({IS_EN},"{esc(eng)}","{esc(ind)}")', ind)
            done += 1
        else:
            report["warnings"].append(f"slip {ref}: not the expected text, left in Indonesian")
    for ref, pairs in SLIP_SWAPS.items():
        if not slip.edit_formula(ref, lambda f, p=pairs: swap(f, p)):
            report["warnings"].append(f"slip {ref}: no formula, left in Indonesian")
        else:
            done += 1
    ref, old, new = SLIP_FOOTER
    if not slip.edit_formula(ref, lambda f: new if f == old else f):
        report["warnings"].append(f"slip {ref}: no formula")
    if "<dataValidations" in slip.tail:
        slip.tail = re.sub(r'<dataValidations count="(\d+)">',
                           lambda m: f'<dataValidations count="{int(m.group(1)) + 1}">' + LANG_VALIDATION,
                           slip.tail, count=1)
    else:                                               # its place: right after conditional formatting / merges
        at = min([i for i in (slip.tail.find("<hyperlinks"), slip.tail.find("<printOptions"),
                              slip.tail.find("<pageMargins")) if i >= 0] or [0])
        slip.tail = slip.tail[:at] + f'<dataValidations count="1">{LANG_VALIDATION}</dataValidations>' + \
            slip.tail[at:]
    report["slip_language"] = done


def text_of(cell: tuple | None, strings: list[str]) -> str | None:
    """The plain text of a text cell (shared string or inline), None for a formula, a number or an empty cell."""
    if not cell or "<f" in cell[1]:
        return None
    if re.search(r'\st="s"', cell[0]):
        v = re.search(r"<v>(\d+)</v>", cell[1])
        return re.sub(r"<[^>]+>", "", strings[int(v.group(1))]) if v and int(v.group(1)) < len(strings) else None
    if re.search(r'\st="inlineStr"', cell[0]):
        return re.sub(r"<[^>]+>", "", cell[1])
    return None


def shared_strings(z: zipfile.ZipFile) -> list[str]:
    try:
        xml = z.read("xl/sharedStrings.xml").decode("utf-8")
    except KeyError:
        return []
    return re.findall(r"<si>(.*?)</si>", xml, re.S)


class SetupView:
    """The Setup sheet seen with the workbook's original letters (P student, Q teacher … AC settings, AV accounts …):
    every reference is moved by the layout (setup_layout, 0.15). raw=True: an exact cell (the person columns)."""

    def __init__(self, sheet: Sheet, layout):
        self.sheet, self.layout = sheet, layout

    def set(self, ref, value, allow_formula=False, style=None, raw=False):
        return self.sheet.set(ref if raw else self.layout.ref(ref), value, allow_formula=allow_formula, style=style)

    def style_of(self, ref, raw=False):
        return self.sheet.style_of(ref if raw else self.layout.ref(ref))

    def cell(self, ref):
        return self.sheet.cell(self.layout.ref(ref))

    def xml(self):
        return self.sheet.xml()

    @property
    def tail(self):
        return self.sheet.tail

    @tail.setter
    def tail(self, value):
        self.sheet.tail = value


FULL_KEY = re.compile(r"'CAPYCOURSE SETUP'!\$P\$6:\$P\$505&amp;\"\|\"&amp;")
FULL_SUMIFS = re.compile(r"(\$C\$10005,'CAPYCOURSE SETUP'!\$[A-Z]+\$12\),)'CAPYCOURSE SETUP'!\$P\$6:INDEX\("
                         r"'CAPYCOURSE SETUP'!\$P\$6:\$P\$505,('CAPYCOURSE SETUP'!\$[A-Z]+\$14)\)")
FULL_LIST = re.compile(r"FILTER\(('CAPYCOURSE SETUP'!\$P\$6:INDEX\('CAPYCOURSE SETUP'!\$P\$6:\$P\$505,"
                       r"('CAPYCOURSE SETUP'!\$[A-Z]+\$14)\)),\1&lt;&gt;\"\"\)")
FULL_AREA = re.compile(r"FILTER\('CAPYCOURSE SETUP'!\$P\$6:\$P\$505,('CAPYCOURSE SETUP'!\$[A-Z]+\$6:\$[A-Z]+\$505=\$[A-Z]+\$1)\)")


def full_name_formulas(xml: str, layout) -> tuple[str, int]:
    """0.15 (owner, 29 Nov 2026: lessons are recorded with the full name): the workbook's formulas that find a student
    by nickname + teacher (RECORDS, the slip, Setup's sessions / payments, the student dropdown lists) find them by
    the full name (Setup Q), or the nickname where no full name is typed. Changed once: a copy of a copy is left as
    it is. -> (xml, how many changed)."""
    q = layout.person_letter("full_name")
    if not q:
        return xml, 0
    S = "'CAPYCOURSE SETUP'!"
    t = layout.c("Q")                                   # the teacher column (Q in the original layout)
    rng = lambda c: f"{S}${c}$6:${c}$505"

    def upto(c, last):
        return f"{S}${c}$6:INDEX({S}${c}$6:${c}$505,{last})"

    def written(full, nick, teacher):
        """student_names in a formula: full name; "Full name (nickname)" when that full name has a course with the
        same teacher under another nickname; the nickname without a full name."""
        return (f'IF({full}="",{nick},IF({differs(full, teacher, nick)},'
                f'{full}&amp;" ("&amp;{nick}&amp;")",{full}))')
    whole = written(rng(q), rng("P"), rng(t))
    xml, a = FULL_KEY.subn(lambda m: f'{whole}&amp;"|"&amp;', xml)
    xml, b = FULL_SUMIFS.subn(lambda m: m.group(1) + written(upto(q, m.group(2)), upto("P", m.group(2)),
                                                             upto(t, m.group(2))), xml)
    xml, c = FULL_LIST.subn(lambda m: f'FILTER({written(upto(q, m.group(2)), m.group(1), upto(t, m.group(2)))},'
                                      f'{m.group(1)}&lt;&gt;"")', xml)
    xml, d = FULL_AREA.subn(lambda m: f"FILTER({whole},{m.group(1)})", xml)
    xml, e = upgrade_written(xml)
    return xml, a + b + c + d + e


def differs(full: str, teacher: str, nick: str) -> str:
    """The formula's test for "(nickname)": the same full name with the same teacher under ANOTHER nickname (0.17:
    two Setup rows that repeat each other are one course, no bracket)."""
    return f'COUNTIFS({full},{full},{teacher},{teacher},{nick},"&lt;&gt;"&amp;{nick})&gt;0'


# 0.15's test, already in the owner's workbooks: "the same full name twice with the same teacher"
_R = r"[^()]*?(?:\([^()]*\)[^()]*?)?"
OLD_WRITTEN = re.compile(rf'COUNTIFS\((?P<f>{_R}),(?P=f),(?P<t>{_R}),(?P=t)\)&gt;1,(?P=f)&amp;" \("&amp;(?P<n>{_R})&amp;"\)"')


def upgrade_written(xml: str) -> tuple[str, int]:
    """0.17 (owner, 2 Dec 2026: "there shouldn't be '(nickname)'"): the 0.15 test in the workbook's formulas becomes
    differs() (same rule as student_names.written_names). Done once; the new form is not matched again."""
    return OLD_WRITTEN.subn(lambda m: f'{differs(m["f"], m["t"], m["n"])},{m["f"]}&amp;" ("&amp;{m["n"]}&amp;")"', xml)


def by_nickname(layout) -> bool:
    return not layout.full_name_mode


def cached(sheet: Sheet, ref: str):
    """The value Excel saved for a cell (e.g. the year in Setup AC11, a formula)."""
    c = sheet.cell(ref)
    v = re.search(r"<v>([^<]*)</v>", c[1]) if c else None
    if not v:
        return None
    try:
        return int(float(v.group(1)))
    except ValueError:
        return None


def same(col: str, current, wanted) -> bool:
    """Excel and app say the same thing. Yes / No columns: Teachers D (active: anything but 'No' = yes), E (admin
    fee free: only 'Yes' = yes), Students U (Active: 'No' stopped, 'Break' on break, else active)."""
    cur, want = norm(current), norm(wanted)
    if col in ("A", "P", "Q", "AQ"):                 # names: Excel matches them without minding capitals
        return cur.casefold() == want.casefold()
    if col == "D":
        return (cur != "No") == (want != "No")
    if col == "E":
        return (cur.lower() == "yes") == (want.lower() == "yes")
    if col == "U":
        meaning = lambda x: {"no": "stopped", "break": "break"}.get(x.lower(), "active")
        return meaning(cur) == meaning(want)
    return cur == want


# ---------------------------------------------------------------- reading the copy's current typed values

def read_typed(path: str) -> dict:
    from openpyxl import load_workbook
    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    wb = load_workbook(path, read_only=True, data_only=False)
    try:
        ws = wb[SETUP]
        # 0.15: columns inserted after P (Full name, WA Number, LINE ID) move the rest; the layout finds them
        from .setup_layout import from_cells
        layout = from_cells([c.value for c in next(ws.iter_rows(min_row=5, max_row=5, min_col=1, max_col=90), ())])

        def raw_grid(r1, r2, c1, c2):
            out = {r: list(v) + [None] * (c2 - c1 + 1 - len(v)) for r, v in zip(
                range(r1, r2 + 1), ws.iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2, values_only=True))}
            return {r: out.get(r, [None] * (c2 - c1 + 1)) for r in range(r1, r2 + 1)}

        def grid(r1, r2, c1, c2):
            """Rows r1..r2 always all there (a sheet that stops earlier: the rest counts as empty rows); columns in the
            original letters (moved by the layout)."""
            return raw_grid(r1, r2, layout.n(c1), layout.n(c2))
        teachers = grid(6, 55, 1, 10)                   # A..J
        nick, rest = raw_grid(6, 505, 16, 16), grid(6, 505, 17, 27)
        students = {r: nick[r] + rest[r] for r in nick}  # P..W typed, X..Z automatic, AA currency (0.13)
        people = {}                                       # 0.15: Setup Q:S full name, WhatsApp, LINE ID per row
        for key, c in layout.person.items():
            for r, v in raw_grid(6, 505, c, c).items():
                people.setdefault(r, {})[key] = v[0]
        rates = grid(6, 25, 37, 40)                     # AK..AN
        pairs = grid(6, 255, 43, 44)                    # AQ..AR
        settings = {r: v[0] for r, v in grid(6, 26, 29, 29).items()}        # AC6..AC26
        accounts = grid(6, 25, 48, 52)                                      # AV..AZ (payment accounts)
        account_head = grid(5, 5, 48, 52)[5]
        hours = grid(HOURS_FIRST, HOURS_LAST, 54, 58)                       # BB..BF (teaching hours, 0.10)
        opening = grid(6, 25, 60, 62)                                       # BH..BJ (opening balances, 0.10)
        opening_head = grid(5, 5, 60, 62)[5]
        hours_head = grid(5, 5, 54, 58)[5]
        lw = wb[LESSONS]
        areas, used, app_ids, pay_ids, lesson_students = [], [0] * AREAS, {}, {}, []
        for i, row in enumerate(lw.iter_rows(min_row=1, max_row=LAST, min_col=2, max_col=1 + AREAS * AREA_WIDTH,
                                             values_only=True), start=1):
            if i == 1:
                areas = [norm(row[s * AREA_WIDTH]) for s in range(AREAS)]
                continue
            if i < FIRST:
                continue
            for s in range(AREAS):
                base = s * AREA_WIDTH
                if any(norm(row[base + f]) for f in (F_DATE, F_STUDENT, F_KIND, F_PAY)):
                    used[s] = i - FIRST + 1
                if norm(row[base + F_STUDENT]):            # 0.15: every row's student, for the full-name rows
                    lesson_students.append((s, i, norm(row[base + F_STUDENT])))
                note = norm(row[base + F_NOTE])
                for m in APP_NOTE.finditer(note):
                    app_ids.setdefault(int(m.group(1)), []).append(
                        {"slot": s, "row": i, "date": norm(row[base + F_DATE]), "student": norm(row[base + F_STUDENT]),
                         "sessions": norm(row[base + F_SESSIONS]), "entered": norm(row[base + F_ENTERED]),
                         F_PAID_INTO: norm(row[base + F_PAID_INTO]), F_RECEIVED: norm(row[base + F_RECEIVED]),
                         F_RECEIVED_ON: norm(row[base + F_RECEIVED_ON])})
                m = APP_PAY.match(norm(row[base + F_ENTERED]))
                if m:
                    pay_ids.setdefault(int(m.group(1)), []).append(
                        {"slot": s, "row": i, **{f: norm(row[base + f]) for f in PAY_RECORD_TYPED}})
        salary_used, salary_ids, months = 0, {}, [norm(v[0]) for v in grid(6, 17, 34, 34).values()]   # AH6:AH17
        salary_cols = salary_columns([])
        if RECORDS in wb.sheetnames:
            rw = wb[RECORDS]
            salary_cols = salary_columns(next(rw.iter_rows(min_row=5, max_row=5, min_col=SALARY_FIRST,
                                                           max_col=SALARY_LAST, values_only=True), []))
            at = {k: col_number(v) - SALARY_FIRST for k, v in salary_cols.items() if v}
            for i, r in enumerate(rw.iter_rows(min_row=PAY_FIRST, max_row=PAY_LAST, min_col=SALARY_FIRST,
                                               max_col=SALARY_LAST, values_only=True), start=PAY_FIRST):
                if norm(r[0]):
                    salary_used = i - PAY_FIRST + 1
                m = APP_SALARY.match(norm(r[at["AE"]]))
                if m:
                    salary_ids.setdefault(int(m.group(1)), []).append(
                        {"row": i, **{c: norm(r[at[c]]) for c in SALARY_COLS}})
        labels = grid(18, 26, 28, 30)                                       # AB18:AD26 (the app's settings)
        expenses = []
        if EXPENSES_SHEET in wb.sheetnames:                                 # CAPY EXPENSES (0.10)
            from .excel_expenses import typed_rows
            expenses = typed_rows(wb[EXPENSES_SHEET])
        return {"teachers": teachers, "students": students, "rates": rates, "pairs": pairs, "settings": settings,
                "hours": hours, "hours_head": hours_head, "expenses": expenses, "opening": opening,
                "opening_head": opening_head,
                "accounts": accounts, "account_head": account_head, "areas": areas, "used": used, "app_ids": app_ids,
                "pay_ids": pay_ids, "salary_used": salary_used, "salary_ids": salary_ids, "salary_cols": salary_cols,
                "layout": layout, "people": people, "lesson_students": lesson_students,
                "months": months if len([m for m in months if m]) == 12 else list(MONTHS), "labels": labels}
    finally:
        wb.close()


SETTING_CELLS = {6: "admin_fee_default", 7: "start_date", 8: "school_name", 9: "slip_footer", 10: "signed_by",
                 18: "slip_footer_en", 19: "slip_title_id", 20: "slip_title_en", 21: "tagline", 22: "contact_line",
                 23: "payment_rule_text", 24: "rule_days", 25: "reminder_stages_text", 26: "healthy_hours"}
# 0.9: the payment rule and the reminder stages, in words (typed in the Excel too; the import reads them back)
RULE_WORDS = {"keep": "Keep teaching", "warn": "Warn", "pause": "Pause lessons"}
STAGE_WORDS = {"before": "3 days before", "day": "On the day", "late3": "3 days late", "late7": "7 days late",
               "late14": "14 days late"}


def rule_from_words(text) -> str | None:
    t = str(text or "").casefold()
    return next((k for k, w in RULE_WORDS.items() if w.casefold() in t or k in t), None)


def stages_from_words(text) -> dict | None:
    """'3 days before, On the day, …' -> {remind_before: 1, …}; None when the cell is empty."""
    if text in (None, ""):
        return None
    t = str(text).casefold()
    return {f"remind_{k}": int(w.casefold() in t) for k, w in STAGE_WORDS.items()}
CLEARABLE = ("tagline", "contact_line")          # emptied in the app: emptied in the copy too
# Setup AB:AD 18-22: settings the app added to the Excel (label, typed value, what it is for)
NEW_SETTINGS = {18: ("Slip footer (English)", "Bottom line of the slip when SLIP H7 is English"),
                19: ("Slip title (Bahasa Indonesia)", "Top line of the slip (SLIP, Bahasa Indonesia)"),
                20: ("Slip title (English)", "Top line of the slip when SLIP H7 is English"),
                21: ("Tagline", "Short line under the school name on the slip (when the app's slip layout shows it)"),
                22: ("Contact line", "Address / phone / website under the school name on the slip (when shown)"),
                23: ("Payment rule", "When lessons are still owed: Keep teaching / Warn / Pause lessons"),
                24: ("Payment rule after (days)", "Days after the lesson before the payment rule applies"),
                25: ("Payment reminders", "Stages on: 3 days before, On the day, 3 days late, 7 days late, 14 days late"),
                26: ("Healthy hours per week", "The most lesson hours a tutor should teach in a week (free slots)")}


def setting_value(key: str, value):
    if value in (None, ""):
        return None
    if key == "admin_fee_default":
        return int(value)
    if key == "start_date":
        return serial(value)
    return value


# ---------------------------------------------------------------- the export

def export(db, source: str, out: str, practice: bool = False) -> dict:
    """Write the app's data into a new copy of `source` at `out`. Returns what was done (counts, warnings).
    practice: the practice copy (made-up data included, marked PRACTICE COPY), only downloaded, never kept."""
    if os.path.abspath(source) == os.path.abspath(out):
        raise ValueError("the source is never written")
    cur = read_typed(source)
    layout = cur["layout"]                              # 0.15: where Setup's columns are in this workbook
    app = app_data(db, practice, full_names=layout.full_name_mode)
    report = {"teacher_cells": 0, "teachers_added": 0, "course_pairs_added": 0, "student_cells": 0,
              "students_added": 0, "rate_cells": 0, "rates_added": 0, "setting_cells": 0, "lessons_added": 0,
              "areas_added": 0, "warnings": [], "path": out}
    with zipfile.ZipFile(source) as z:
        paths = sheet_paths(z)
        setup = SetupView(Sheet(z.read(paths[SETUP]).decode("utf-8")), layout)
        lessons_xml = Sheet(z.read(paths[LESSONS]).decode("utf-8"))
        records = Sheet(z.read(paths[RECORDS]).decode("utf-8")) if RECORDS in paths else None
        slip = Sheet(z.read(paths[SLIP]).decode("utf-8")) if SLIP in paths else None
        if slip is not None:                             # the slip code reads its marker and Setup cells through these
            slip.shared, slip.layout = shared_strings(z), layout
        year = cached(setup, "AC11")

        # Teachers A:J
        rows = {norm(v[0]).lower(): r for r, v in cur["teachers"].items() if norm(v[0])}
        free = [r for r, v in cur["teachers"].items() if not norm(v[0])]
        for t in app["tutors"]:
            r = rows.get(t["name"].lower())
            if r is None:
                if not free:
                    report["warnings"].append("teachers: no free row in Setup A6:A55")
                    continue
                r = free.pop(0)
                report["teachers_added"] += 1
            for col, wanted in teacher_cells(t).items():
                current = cur["teachers"][r][col_number(col) - 1]
                if not same(col, current, wanted):
                    setup.set(f"{col}{r}", wanted)
                    report["teacher_cells"] += 1
        # Teacher courses AQ:AR (only added; a pair is never removed)
        have = {(norm(v[0]).lower(), norm(v[1]).lower()) for v in cur["pairs"].values() if norm(v[0])}
        free = [r for r, v in cur["pairs"].items() if not norm(v[0])]
        for name, subject in app["pairs"]:
            if (name.lower(), subject.lower()) not in have and free:
                r = free.pop(0)
                setup.set(f"AQ{r}", name)
                setup.set(f"AR{r}", subject)
                have.add((name.lower(), subject.lower()))
                report["course_pairs_added"] += 1
        # Students P:W (one row per course; 0.17: a course's rows found by setup_rows)
        placed = setup_rows(app["courses"], cur)
        free = [r for r, v in cur["students"].items() if not norm(v[0])]
        for c, r in ((c, r) for c in app["courses"] for r in (placed.get(c["id"]) or [None])):
            if r is None:
                if not free:
                    report["warnings"].append("students: no free row in Setup P6:P505")
                    continue
                r = free.pop(0)
                report["students_added"] += 1
            for col, wanted in student_cells(c).items():
                current = cur["students"][r][col_number(col) - col_number("P")]
                if not same(col, current, wanted):
                    setup.set(f"{col}{r}", wanted, style=setup.style_of(f"W{r}") if col == "AA" else None)
                    report["student_cells"] += 1
            for key, col_n in layout.person.items():     # 0.15: Setup Q:S full name, WhatsApp, LINE ID
                wanted = c.get(key)
                if wanted and norm(cur["people"].get(r, {}).get(key)) != norm(wanted):
                    letter = col_letter(col_n)
                    setup.set(f"{letter}{r}", str(wanted), style=setup.style_of(f"{letter}{r}", raw=True) or
                              setup.style_of(f"P{r}"), raw=True)
                    report["student_cells"] += 1
        # Course rates AK:AN
        rows = {(norm(v[0]).lower(), norm(v[1]).lower()): r for r, v in cur["rates"].items() if norm(v[0])}
        free = [r for r, v in cur["rates"].items() if not norm(v[0])]
        for rate in app["rates"]:
            key = (rate["subject"].lower(), rate["class_type"].lower())
            r = rows.get(key)
            if r is None:
                if not free:
                    report["warnings"].append("course rates: no free row in Setup AK6:AK25")
                    continue
                r = free.pop(0)
                report["rates_added"] += 1
            for i, (col, wanted) in enumerate(zip(("AK", "AL", "AM", "AN"), (rate["subject"], rate["class_type"],
                                                                            rate["price"], rate["admin_fee"]))):
                if not same(col, cur["rates"][r][i], wanted):
                    setup.set(f"{col}{r}", wanted)
                    report["rate_cells"] += 1
        # Settings AC6:AC10 and the app's own AC18:AC22 (labels in AB, what they are for in AD, like row 17)
        for r, (label, what) in NEW_SETTINGS.items():
            if norm(cur["labels"][r][0]) != label:
                setup.set(f"AB{r}", label, style=setup.style_of("AB17"))
                setup.set(f"AD{r}", what, style=setup.style_of("AD17"))
                if setup.style_of("AC17") and not norm(cur["labels"][r][1]):
                    setup.set(f"AC{r}", None, style=setup.style_of("AC17"))    # looks like the other typed settings
        for r, key in SETTING_CELLS.items():
            wanted = setting_value(key, app["settings"].get(key))
            if wanted is not None and not same("AC", cur["settings"].get(r), wanted):
                setup.set(f"AC{r}", wanted)
                report["setting_cells"] += 1
            elif wanted is None and key in CLEARABLE and norm(cur["settings"].get(r)):
                setup.set(f"AC{r}", None)
                report["setting_cells"] += 1
        # Payment accounts AV5:AZ25 (a new typed block: headers look like the other typed headers, e.g. AQ5)
        report["account_cells"] = 0
        if [norm(v) for v in cur["account_head"]] != list(ACCOUNT_HEAD):
            head_style, cell_style = setup.style_of("AQ5"), setup.style_of("AQ6")
            for col, text in zip(ACCOUNT_COLS, ACCOUNT_HEAD):
                setup.set(f"{col}5", text, style=head_style)
        else:
            cell_style = None
        rows = {norm(v[0]).lower(): r for r, v in cur["accounts"].items() if norm(v[0])}
        free = [r for r, v in cur["accounts"].items() if not norm(v[0])]
        for a in app["accounts"]:
            r = rows.get(a["name"].lower())
            if r is None:
                if not free:
                    report["warnings"].append("payment accounts: no free row in Setup AV6:AV25")
                    continue
                r = free.pop(0)
            for i, (col, wanted) in enumerate(account_cells(a).items()):
                if wanted is not None and not same(col, cur["accounts"][r][i], wanted):
                    setup.set(f"{col}{r}", str(wanted), style=cell_style)    # text: leading zeros stay
                    report["account_cells"] += 1
        # Teaching hours BB5:BF105 (0.10, a new typed block next to the accounts): the app's hours, every row
        report["hours_cells"] = 0
        if [norm(v) for v in cur["hours_head"]] != list(HOURS_HEAD):
            head_style, hours_style = setup.style_of("AQ5"), setup.style_of("AQ6")
            for c, text in zip(HOURS_COLS, HOURS_HEAD):
                setup.set(f"{c}5", text, style=head_style)
        else:
            hours_style = None
        in_excel = {hours_from_cells(v) for v in cur["hours"].values()} - {None}
        in_app = {(h["tutor_name"], h["weekday"], h["start_time"], h["end_time"], h["tz"]) for h in app["hours"]}
        if {(x[0].casefold(),) + x[1:] for x in in_excel} - {(x[0].casefold(),) + x[1:] for x in in_app}:
            report["warnings"].append("teaching hours: the Excel has hours the app does not have; import this file "
                                      "first (Data → Import), else they are not in the new copy")
        wanted_rows = [hours_cells(h) for h in app["hours"]][:HOURS_LAST - HOURS_FIRST + 1]
        if len(app["hours"]) > len(wanted_rows):
            report["warnings"].append("teaching hours: more than 100 rows; the rest is not in Setup BB6:BF105")
        for i, r in enumerate(range(HOURS_FIRST, HOURS_LAST + 1)):
            want = wanted_rows[i] if i < len(wanted_rows) else (None,) * 5
            for j, c in enumerate(HOURS_COLS):
                if norm(cur["hours"][r][j]) != norm(want[j]):
                    setup.set(f"{c}{r}", want[j], style=hours_style)
                    report["hours_cells"] += 1
        # Opening balances BH5:BJ25 (0.10): every account of the app, its opening balance and the date of it
        report["opening_cells"] = 0
        if [norm(v) for v in cur["opening_head"]] != list(OPENING_HEAD):
            head_style, cell_style, date_style = setup.style_of("AQ5"), setup.style_of("AQ6"), setup.style_of("I6")
            for c, text in zip(OPENING_COLS, OPENING_HEAD):
                setup.set(f"{c}5", text, style=head_style)
        else:
            cell_style = date_style = None
        rows = {norm(v[0]).lower(): r for r, v in cur["opening"].items() if norm(v[0])}
        free = [r for r, v in cur["opening"].items() if not norm(v[0])]
        for a in app["accounts"]:
            r = rows.get(a["name"].lower())
            if r is None:
                if not free:
                    report["warnings"].append("opening balances: no free row in Setup BH6:BH25")
                    continue
                r = free.pop(0)
            for i, (c, wanted) in enumerate(zip(OPENING_COLS, opening_cells(a))):
                if norm(cur["opening"][r][i]) != norm(wanted):
                    setup.set(f"{c}{r}", wanted, style=date_style if c == "BJ" else cell_style)
                    report["opening_cells"] += 1
        # E1: "Break" in the students' Active dropdown (U6:U505)
        active_sq = re.escape(layout.sqref("U6:U505"))
        setup.tail = re.sub(rf'(<dataValidation [^>]*sqref="{active_sq}"[^>]*>\s*<formula1>)"Yes,No"(</formula1>)',
                            r'\1"Yes,No,Break"\2', setup.tail, count=1)        # the dropdowns follow the cells
        # 0.13: the students' currency AA (typed header like the others, a dropdown IDR / NTD)
        setup.set("AA5", CURRENCY_HEAD, style=setup.style_of("W5"))
        currency_dv = CURRENCY_VALIDATION.replace('sqref="AA6:AA505"', f'sqref="{layout.sqref("AA6:AA505")}"')
        if f'sqref="{layout.sqref("AA6:AA505")}"' not in setup.tail:
            if "<dataValidations" in setup.tail:
                setup.tail = re.sub(r'<dataValidations count="(\d+)">',
                                    lambda m: f'<dataValidations count="{int(m.group(1)) + 1}">' + currency_dv,
                                    setup.tail, count=1)
            else:
                at = setup.tail.find("<pageMargins")
                at = at if at >= 0 else setup.tail.find("</worksheet>")
                setup.tail = setup.tail[:at] + f'<dataValidations count="1">{currency_dv}</dataValidations>' + \
                    setup.tail[at:]

        # Lessons: Present lessons into their tutor's area, never twice
        areas = list(cur["areas"])
        used = list(cur["used"])
        report["lessons_updated"] = 0
        for les in app["lessons"]:
            if les["id"] in cur["app_ids"]:                     # already in the copy: only add what came later
                where = cur["app_ids"][les["id"]][0]
                wanted = lesson_cells(les)
                changed = False
                for field in UPDATED_LATER:
                    if wanted[field] is not None and norm(wanted[field]) != where[field]:
                        lessons_xml.set(f"{area_col(where['slot'], field)}{where['row']}", wanted[field])
                        changed = True
                report["lessons_updated"] += changed
                continue
            name = (les["tutor_name"] or "").lower()
            slot = next((s for s, a in enumerate(areas) if a.lower() == name), None)
            if slot is None:
                slot = next((s for s, a in enumerate(areas) if not a), None)
                if slot is None:
                    report["warnings"].append("lessons: no free teacher area")
                    continue
                areas[slot] = les["tutor_name"]
                lessons_xml.set(f"{area_col(slot, 0)}1", les["tutor_name"])
                report["areas_added"] += 1
            row = FIRST + used[slot]
            if row > LAST:
                report["warnings"].append(f"lessons: teacher area {slot + 1} is full")
                continue
            for field, value in lesson_cells(les).items():
                if value is not None:
                    lessons_xml.set(f"{area_col(slot, field)}{row}", value, allow_formula=(field == F_ENTERED))
            used[slot] += 1
            report["lessons_added"] += 1

        # Bonuses and corrections typed in the app: rows of their tutor's area, never twice (Entered by "… pay #id")
        report.update(pay_added=0, pay_updated=0, salary_added=0, salary_updated=0)
        app_pay = {p["id"]: p for p in app["pay_records"]}
        for pid in set(cur["pay_ids"]) - set(app_pay):
            report["warnings"].append(f"app bonus / correction #{pid} was removed in the app; it is still in the "
                                      f"copy (row {cur['pay_ids'][pid][0]['row']}): delete that row in Excel")
        for p in app["pay_records"]:
            if not year or not (p["day"] or "").startswith(str(year)):
                report["warnings"].append(f"app bonus / correction #{p['id']}: not this file's year, not written")
                continue
            wanted = pay_record_cells(p)
            if p["id"] in cur["pay_ids"]:
                where = cur["pay_ids"][p["id"]][0]
                changed_row = False
                for field in PAY_RECORD_TYPED:
                    if norm(wanted[field]) != where[field]:
                        lessons_xml.set(f"{area_col(where['slot'], field)}{where['row']}", wanted[field])
                        changed_row = True
                report["pay_updated"] += changed_row
                continue
            name = (p["tutor_name"] or "").lower()
            slot = next((s for s, a in enumerate(areas) if a.lower() == name), None)
            if slot is None:
                slot = next((s for s, a in enumerate(areas) if not a), None)
                if slot is None:
                    report["warnings"].append("bonus / correction: no free teacher area")
                    continue
                areas[slot] = p["tutor_name"]
                lessons_xml.set(f"{area_col(slot, 0)}1", p["tutor_name"])
                report["areas_added"] += 1
            row = FIRST + used[slot]
            if row > LAST:
                report["warnings"].append(f"bonus / correction: teacher area {slot + 1} is full")
                continue
            for field, value in wanted.items():
                if value is not None:
                    lessons_xml.set(f"{area_col(slot, field)}{row}", value, allow_formula=(field == F_ENTERED))
            used[slot] += 1
            report["pay_added"] += 1

        # Salary payments typed in the app: RECORDS U:Z after the used rows (+ AE "App · … · salary #id")
        if records is not None:
            next_row = PAY_FIRST + cur["salary_used"]
            app_salary = {s["id"]: s for s in app["salary"]}
            for sid in set(cur["salary_ids"]) - set(app_salary):
                report["warnings"].append(f"app salary payment #{sid} was removed in the app; it is still in the "
                                          f"copy (row {cur['salary_ids'][sid][0]['row']}): delete that row in Excel")
            for s in app["salary"]:
                if not year or not s["month"].startswith(str(year)):
                    report["warnings"].append(f"app salary payment #{s['id']}: not this file's year, not written")
                    continue
                wanted = salary_cells(s, cur["months"])
                if s["id"] in cur["salary_ids"]:
                    where = cur["salary_ids"][s["id"]][0]
                    changed_row = False
                    for col in SALARY_COLS:
                        if norm(wanted[col]) != where[col]:
                            records.set(f"{cur['salary_cols'][col]}{where['row']}", wanted[col])
                            changed_row = True
                    report["salary_updated"] += changed_row
                    continue
                if next_row > PAY_LAST:
                    report["warnings"].append("salary payments: RECORDS U6:U1005 is full")
                    continue
                for col, value in wanted.items():               # Note / Entered by where their headers are (0.15)
                    if value is not None:
                        records.set(f"{cur['salary_cols'][col]}{next_row}", value, allow_formula=(col == "AE"))
                next_row += 1
                report["salary_added"] += 1

        # The slip: in two languages (SLIP H7, once), then in the app's layout (order, hidden parts, titles, colour,
        # logo; every time, so a changed layout reaches the copy)
        changed, added = {}, {}
        workbook_xml = z.read("xl/workbook.xml").decode("utf-8")
        types_xml = z.read("[Content_Types].xml").decode("utf-8")
        if slip is not None:
            add_language(slip, shared_strings(z), report)
            changed.update(slip_layout_parts(z, paths[SLIP], slip, app, report, added))
            if "workbook" in report.get("_slip", {}):
                workbook_xml = report["_slip"].pop("workbook")(workbook_xml)
            if "types" in report.get("_slip", {}):
                types_xml = report["_slip"].pop("types")(types_xml)
            report.pop("_slip", None)

        # CAPY FINANCE: the money overview as one formatted sheet (formulas on RECORDS, app's values cached)
        rels_xml = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        if records is not None and year:
            part, workbook_xml, rels_xml, types_xml, sheet_xml, styles = money_sheet(
                db, z, paths, records, year, workbook_xml, rels_xml, types_xml,
                changed.get("xl/styles.xml", z.read("xl/styles.xml")).decode("utf-8"), app, report)
            changed["xl/styles.xml"] = styles.encode("utf-8")
            (changed if part in z.namelist() else added)[part] = layout.formula(sheet_xml).encode("utf-8")
        # CAPY LESSON REPORTS (0.9): every reported lesson of the year, one formatted sheet
        if year:
            from . import excel_money as xm
            from . import excel_reports as xr
            from .brand import COLORS, DEFAULT_COLOR
            part, workbook_xml, rels_xml, types_xml = xm.place(set(z.namelist()) | set(added), workbook_xml,
                                                               rels_xml, types_xml, paths.get(xr.SHEET), xr.SHEET)
            rows = xr.reports(db, str(year), practice)
            rgb = COLORS.get(app["settings"].get("brand_color"), COLORS[DEFAULT_COLOR])["excel"]
            styles = changed.get("xl/styles.xml", z.read("xl/styles.xml")).decode("utf-8")
            from . import schedule
            d = schedule.today_in("+7")
            units, tasks = xr.syllabus(db, str(year), practice, rows), xr.task_rows(db, str(year), practice)
            sheet_xml, styles, last = xr.build(rows, str(year), f"{d.day} {d.strftime('%b %Y')}", styles, rgb,
                                               practice, xr.months(db, rows), units, tasks)
            changed["xl/styles.xml"] = styles.encode("utf-8")
            (changed if part in z.namelist() else added)[part] = layout.formula(sheet_xml).encode("utf-8")
            report["reports_sheet"] = (f"{xr.SHEET}: {len(rows)} lesson reports, {len(units)} syllabus units, "
                                       f"{len(tasks)} tasks")
            # CAPY EXPENSES (0.10): the year's expenses as a typed sheet (rows typed in Excel come back on import)
            from . import excel_expenses as xe
            from .expenses import categories, rows as expense_rows
            from .money import current_rate
            waiting = [e for e in cur["expenses"] if not e["app_id"]]
            if waiting:
                report["warnings"].append(f"{xe.SHEET}: {len(waiting)} expenses typed in this Excel are not in the "
                                          "app yet; import this file first (Data → Import), else they are not in "
                                          "the new copy")
            part, workbook_xml, rels_xml, types_xml = xm.place(set(z.namelist()) | set(added), workbook_xml,
                                                               rels_xml, types_xml, paths.get(xe.SHEET), xe.SHEET)
            items = expense_rows(db, str(year), current_rate(db, fetch=False)["idr_per_ntd"], real_only=not practice)
            styles = changed.get("xl/styles.xml", z.read("xl/styles.xml")).decode("utf-8")
            sheet_xml, styles, _used = xe.build(items, [c["name"] for c in categories(db)], str(year),
                                                f"{d.day} {d.strftime('%b %Y')}", styles, rgb, practice)
            changed["xl/styles.xml"] = styles.encode("utf-8")
            (changed if part in z.namelist() else added)[part] = layout.formula(sheet_xml).encode("utf-8")
            report["expenses_sheet"] = f"{xe.SHEET}: {len(items)} expenses"

        # write the copy: changed sheets replaced, the calculation chain dropped, everything else byte for byte
        # 0.15 (owner, 29 Nov 2026): lessons recorded with the full name: every lesson row's student written by
        # nickname is rewritten with the full name of that nickname + teacher (the app's own rows already are)
        if layout.full_name_mode:
            # 0.17: also the older forms ("Full name (nickname)" no longer needed, a name from before a correction),
            # through the one helper of the pay rules; a name that could mean two courses is left as it is
            from .student_names import aliases, name_keys, text_key, written_names
            by_tutor = [{**c, "tutor_id": text_key(c["tutor_name"])} for c in app["courses"]]
            labels = written_names(by_tutor)
            tutor_names = {t["id"]: text_key(t["name"]) for t in app["tutors"]}
            keys = name_keys(by_tutor, [(tutor_names.get(tid), old, cid) for tid, old, cid in aliases(db)
                                        if tid in tutor_names])
            report["lesson_names"] = 0
            for slot, row, student in cur["lesson_students"]:
                teacher = text_key(areas[slot] if slot < len(areas) else "")
                cid = keys.get((teacher, text_key(student)))
                written = labels.get(cid)
                if written and written != student:
                    lessons_xml.set(f"{col_letter(2 + slot * AREA_WIDTH + F_STUDENT)}{row}", written)
                    report["lesson_names"] += 1
        changed.update({paths[SETUP]: setup.xml().encode("utf-8"), paths[LESSONS]: lessons_xml.xml().encode("utf-8")})
        if records is not None and records.changed:
            changed[paths[RECORDS]] = records.xml().encode("utf-8")
        if slip is not None and slip.changed:
            changed[paths[SLIP]] = slip.xml().encode("utf-8")
        # 0.13 (owner, 28 Nov 2026): RECORDS M / N and the slip follow the students' currency (Setup AA)
        report["currency_formulas"] = 0
        for sheet in (RECORDS, SLIP):
            if sheet in paths:
                xml = changed.get(paths[sheet], z.read(paths[sheet])).decode("utf-8")
                xml, n = currency_formulas(xml)
                if n:
                    changed[paths[sheet]] = xml.encode("utf-8")
                    report["currency_formulas"] += n
        # 0.15: the formulas that find a student by nickname + teacher find them by full name (Setup Q) + teacher
        if layout.full_name_mode:
            report["full_name_formulas"] = 0
            for sheet in (RECORDS, SLIP, SETUP, LESSONS):
                if sheet in paths:
                    xml = changed.get(paths[sheet], z.read(paths[sheet])).decode("utf-8")
                    xml, n = full_name_formulas(xml, layout)
                    if n:
                        changed[paths[sheet]] = xml.encode("utf-8")
                        report["full_name_formulas"] += n
        # 0.13 (owner, 28 Nov 2026): the WORKFLOW sheet explains the newer sheets and the steps with the app too
        # 0.14 (owner, 28 Nov 2026): the sheet is called WORKFLOW_CHANGE NOTE in the copy and carries the change
        # note: what changed since the previous export (change_notes; the export log keeps it too)
        from . import excel_workflow as xw
        from .change_notes import export_note
        note = export_note(db, practice)
        report["note"] = note
        wf_part = paths.get(xw.SHEET) or paths.get(xw.OLD_SHEET)
        if wf_part:
            made = xw.build(z.read(wf_part).decode("utf-8"), shared_strings(z), note=note_for_sheet(note),
                            layout=cur["layout"], salary_cols=cur["salary_cols"])     # 0.16: the workbook's letters
            if made:
                changed[wf_part] = made[0].encode("utf-8")
                report["workflow"] = f"{xw.SHEET}: {made[1]} lines from the app"
                if xw.SHEET not in paths:                 # the owner's WORKFLOW: renamed in the copy
                    workbook_xml = rename_sheet(workbook_xml, xw.OLD_SHEET, xw.SHEET)
            else:
                report["warnings"].append(f"{xw.SHEET}: not in the expected layout (no ALUR KERJA): left as it is")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in z.infolist():
                name = info.filename
                if name == "xl/calcChain.xml":
                    continue
                data = z.read(name)
                if name in added:                                   # an earlier copy's app logo: the new one
                    continue
                if name in changed:
                    data = changed[name]
                elif name == "xl/workbook.xml":
                    data = _recalc_on_open(workbook_xml).encode("utf-8")
                elif name == "[Content_Types].xml":
                    data = re.sub(r'<Override [^>]*PartName="/xl/calcChain\.xml"[^>]*/>', "",
                                  types_xml).encode("utf-8")
                elif name == "xl/_rels/workbook.xml.rels":
                    data = re.sub(r'<Relationship [^>]*Target="[^"]*calcChain\.xml"[^>]*/>', "",
                                  rels_xml).encode("utf-8")
                else:
                    zout.writestr(info, data)                       # untouched: same bytes, same settings
                    continue
                new = zipfile.ZipInfo(name, date_time=info.date_time)
                new.compress_type = zipfile.ZIP_DEFLATED
                new.external_attr = info.external_attr
                zout.writestr(new, data)
            for name, data in added.items():                        # new parts (the app's logo picture)
                if not data:                                        # an earlier copy's app logo, now replaced
                    continue
                new = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                new.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(new, data)
    return report


APP_LOGO = "xl/media/capy_app_logo"              # + .png / .jpeg: the app's logo in the copy


def rename_sheet(workbook_xml: str, old: str, new: str) -> str:
    """A sheet's name in workbook.xml, and the defined names that point at it."""
    workbook_xml = workbook_xml.replace(f'name="{old}"', f'name="{new}"', 1)
    q = new.replace("'", "''")
    return re.sub(rf"(<definedName[^>]*>[^<]*?)(?:'{re.escape(old)}'|(?<![A-Za-z_'])\b{re.escape(old)})!",
                  lambda m: f"{m.group(1)}'{q}'!", workbook_xml)


def note_for_sheet(note: dict) -> dict:
    """The change note in the sheet's words: a title (when, compared with which export, how many changes) and one
    line per change."""
    from .change_notes import line, summary
    from datetime import timedelta, timezone
    when = datetime.now(timezone(timedelta(hours=7))).strftime("%d %b %Y %H:%M")          # Indonesia time
    n = summary(note["entries"])
    prev = note.get("previous")
    if not prev:
        title = (f"Ekspor {when}: ekspor pertama dengan catatan perubahan. Ekspor berikutnya dibandingkan dengan "
                 "ekspor ini.")
        return {"title": title.replace("  ", " "), "lines": []}
    title = (f"Ekspor {when}, dibandingkan dengan ekspor #{prev['id']} ({(prev.get('made_at') or '')[:16].replace('T', ' ')} UTC): "
             f"{n['added']} baru, {n['changed']} berubah, {n['removed']} dihapus.")
    lines = [line(e) for e in note["entries"]] or ["Tidak ada perubahan sejak ekspor sebelumnya."]
    return {"title": title.replace("  ", " "), "lines": lines}


def money_numbers(db, year, practice: bool = False, rate: float | None = None) -> dict:
    """The app's numbers for CAPY FINANCE (without the practice people, unless it is the practice copy), for the
    workbook's year; rate: IDR per NTD (default today's)."""
    from . import schedule
    from .money import current_rate
    from .money_overview import sheet_numbers
    from .tutor_pay import Rules
    rate = rate or current_rate(db, fetch=False)["idr_per_ntd"]
    return sheet_numbers(db, Rules.from_db(db, rate), str(year), schedule.today_in("+7"), rate, not practice)


def money_sheet(db, z, paths, records: Sheet, year, workbook_xml, rels_xml, types_xml, styles, app, report):
    """CAPY FINANCE in the copy (owner, 27 Nov 2026: the money overview inside the one Excel file, one sheet,
    properly formatted). -> (part, workbook, rels, types, sheet XML, styles)."""
    from . import excel_money as xm
    from .brand import COLORS, DEFAULT_COLOR
    numbers = money_numbers(db, year, app.get("practice", False))
    has_block = xm.has_records_block(records.xml(), shared_strings(z))
    existing = paths.get(xm.SHEET) or paths.get(xm.OLD_SHEET)
    if xm.OLD_SHEET in paths:                       # 0.8-0.10's name, CAPY BILLED MONEY: renamed (owner, 27 Nov 2026)
        workbook_xml = workbook_xml.replace(f'name="{xm.OLD_SHEET}"', f'name="{xm.SHEET}"', 1)
    part, workbook_xml, rels_xml, types_xml = xm.place(set(z.namelist()), workbook_xml, rels_xml, types_xml,
                                                       existing)
    rgb = COLORS.get(app["settings"].get("brand_color"), COLORS[DEFAULT_COLOR])["excel"]
    sheet_xml, styles, last = xm.build(numbers, styles, rgb, has_block)
    report["money_sheet"] = f"{xm.SHEET}: {last} rows" + ("" if has_block else " (no RECORDS block: values only)")
    return part, workbook_xml, rels_xml, types_xml, sheet_xml, styles


def slip_layout_parts(z, sheet_path: str, slip: Sheet, app: dict, report: dict, added: dict) -> dict:
    """The slip in the app's layout (excel_slip): the sheet's rows, its styles, the logo's place and picture, the
    print area. Returns the changed parts; new parts go into `added`; workbook / content types changes are handed
    back through report['_slip']."""
    from .brand import COLORS, DEFAULT_COLOR
    from . import excel_slip as xs
    lay = app["layout"]
    texts = {"tagline": app["settings"].get("tagline"), "contact": app["settings"].get("contact_line")}
    placed = xs.arrange(slip, lay, texts, report)
    xs.set_texts(slip, placed["rows"])
    out = {}
    color = COLORS.get(app["settings"].get("brand_color"), COLORS[DEFAULT_COLOR])["excel"]
    styles = z.read("xl/styles.xml").decode("utf-8")
    new_styles = xs.restyle(slip, styles, lay, placed, color)
    if new_styles != styles:
        out["xl/styles.xml"] = new_styles.encode("utf-8")
    report["_slip"] = {"workbook": lambda wb: xs.print_area(wb, placed["last_shown"])}
    names = set(z.namelist())
    found = xs.drawing_path(names, z.read, sheet_path)
    report["slip_logo"] = "none"
    if found and found[0] in names:
        dpath, rpath = found
        logo = app.get("logo")
        drawing = z.read(dpath).decode("utf-8")
        rels = z.read(rpath).decode("utf-8")
        size = None
        if logo:
            ext = "png" if logo["mime"] == "image/png" else "jpeg"
            target = xs.image_target(rels)
            current = xs.resolve(dpath, target) if target else None
            if current is None or current not in names or z.read(current) != logo["bytes"]:   # another picture
                name = f"{APP_LOGO}.{ext}"
                for old in names:
                    if old.startswith(APP_LOGO):
                        added[old] = b""                               # an earlier app logo: dropped
                added.pop(name, None)
                added[name] = logo["bytes"]
                rel_target = posixpath.relpath(name, posixpath.dirname(dpath))
                rels = re.sub(r'<Relationship [^>]*Type="[^"]*/image"[^>]*/>',
                              lambda m: re.sub(r'Target="[^"]+"', f'Target="{rel_target}"', m.group(0)), rels,
                              count=1)
                out[rpath] = rels.encode("utf-8")
                if f'Extension="{ext}"' not in z.read("[Content_Types].xml").decode("utf-8"):
                    mime = logo["mime"]
                    report["_slip"]["types"] = lambda t: t.replace(
                        "<Default ", f'<Default Extension="{ext}" ContentType="{mime}"/><Default ', 1)
                report["slip_logo"] = "app logo"
            else:
                report["slip_logo"] = "the Excel's own"
            size = (logo.get("width"), logo.get("height"))
        new_drawing = xs.place_logo(drawing, lay, placed["rows"]["title"], size)
        if new_drawing != drawing:
            out[dpath] = new_drawing.encode("utf-8")
    report["slip_layout"] = ", ".join(b for b in lay["order"] if lay["shown"][b])
    return out


def _recalc_on_open(wb: str) -> str:
    if "<calcPr" in wb:
        if "fullCalcOnLoad=" in wb:
            return re.sub(r'fullCalcOnLoad="[^"]*"', 'fullCalcOnLoad="1"', wb)
        return wb.replace("<calcPr", '<calcPr fullCalcOnLoad="1"', 1)
    for tag in ("<oleSize", "<customWorkbookViews", "<pivotCaches", "<smartTagPr", "<smartTagTypes",
                "<webPublishing", "<fileRecoveryPr", "<webPublishObjects", "<extLst", "</workbook>"):
        if tag in wb:
            return wb.replace(tag, '<calcPr fullCalcOnLoad="1"/>' + tag, 1)
    return wb


# ---------------------------------------------------------------- the check (runs at the end of every build)

MODIFIED_PARTS = {"xl/workbook.xml", "[Content_Types].xml", "xl/_rels/workbook.xml.rels", "xl/calcChain.xml"}


def verify(db, export_path: str, source_path: str, practice: bool = False) -> list[str]:
    """Problems found (cell references and counts, never names); empty = the copy is right. practice: the practice
    copy (checked against the app with the practice data)."""
    problems = []
    before = read_typed(source_path)
    L = before["layout"]                             # 0.15: where Setup's columns are
    with zipfile.ZipFile(source_path) as src, zipfile.ZipFile(export_path) as exp:
        paths = sheet_paths(src)
        from . import excel_workflow as xw
        allowed = MODIFIED_PARTS | {paths[SETUP], paths[LESSONS]} | {paths[s] for s in (RECORDS, SLIP, xw.SHEET,
                                                                                        xw.OLD_SHEET) if s in paths}
        if SLIP in paths:                                # the slip's look and logo (0.6): styles, its drawing
            from . import excel_slip as xs
            allowed.add("xl/styles.xml")
            found = xs.drawing_path(set(src.namelist()), src.read, paths[SLIP])
            if found:
                allowed |= set(found)
        from .excel_money import SHEET as MONEY_SHEET
        from .excel_reports import SHEET as REPORTS_SHEET
        money_part = sheet_paths(exp).get(MONEY_SHEET)
        reports_part = sheet_paths(exp).get(REPORTS_SHEET)
        expenses_part = sheet_paths(exp).get(EXPENSES_SHEET)
        app_parts = (money_part, reports_part, expenses_part)
        allowed.add("xl/styles.xml")                     # the app's sheets bring their own styles (0.8, 0.9)
        allowed |= {p for p in app_parts if p}
        if exp.testzip() is not None:
            problems.append("the copy is damaged (zip check)")
        src_names, exp_names = set(src.namelist()), set(exp.namelist())
        allowed |= {n for n in src_names if n.startswith(APP_LOGO)}          # an earlier copy's app logo
        if {n for n in exp_names - src_names if not n.startswith(APP_LOGO) and n not in app_parts}:
            problems.append(f"unexpected parts in the copy: {len(exp_names - src_names)}")
        if "xl/calcChain.xml" in exp_names:
            problems.append("the calculation chain is still there")
        for name in src_names - allowed:
            if name not in exp_names or src.read(name) != exp.read(name):
                problems.append(f"a part changed that must stay the same: {name}")
        import xml.etree.ElementTree as ET
        for name in {n for n in allowed if n.endswith((".xml", ".rels"))} - {"xl/calcChain.xml"}:
            if name not in src_names and name not in exp_names:
                continue
            # every changed part must still be well-formed XML
            try:
                ET.fromstring(exp.read(name))
            except ET.ParseError:
                problems.append(f"a changed part is not readable: {name}")
            except KeyError:
                problems.append(f"a part is missing: {name}")
        wf_src = paths.get(xw.SHEET) or paths.get(xw.OLD_SHEET)
        if wf_src and xw.build(src.read(wf_src).decode("utf-8"), shared_strings(src)):
            exp_paths = sheet_paths(exp)
            if xw.SHEET not in exp_paths or xw.OLD_SHEET in exp_paths:
                problems.append(f"the WORKFLOW sheet is not named {xw.SHEET} in the copy")
            else:
                problems += xw.check(exp.read(exp_paths[xw.SHEET]).decode("utf-8"), shared_strings(exp),
                                     src.read(wf_src).decode("utf-8"), shared_strings(src),
                                     layout=L, salary_cols=before["salary_cols"])
        for sheet in (SETUP, LESSONS, RECORDS):
            if sheet not in paths:
                continue
            a, b = src.read(paths[sheet]).decode("utf-8"), exp.read(paths[sheet]).decode("utf-8")
            extra = 1 if sheet == SETUP and f'sqref="{L.sqref("AA6:AA505")}"' not in a else 0   # 0.13: currency
            if dropdown_count(a) + extra != dropdown_count(b):
                problems.append(f"{sheet}: dropdowns {dropdown_count(a)} -> {dropdown_count(b)}")
            if sheet == SETUP and formula_count(a) != formula_count(b):
                problems.append(f"{sheet}: formulas {formula_count(a)} -> {formula_count(b)}")
            if shared_orphans(b):
                problems.append(f"{sheet}: {shared_orphans(b)} shared formula cells lost their source (Excel would "
                                "refuse the file)")
        if SLIP in paths:
            app_now = app_data(db, practice, full_names=L.full_name_mode)
            slip_after = exp.read(paths[SLIP]).decode("utf-8")
            problems += check_slip(src.read(paths[SLIP]).decode("utf-8"), slip_after, app_now, shared_strings(exp),
                                   shared_strings(src), L)
            problems += check_slip_parts(exp, paths[SLIP], slip_after, app_now)
        year_now = cached(SetupView(Sheet(exp.read(paths[SETUP]).decode("utf-8")), L), "AC11")
        if RECORDS in paths and year_now:
            problems += money_cells_rate_aware(exp, money_part, db, year_now, practice, L)
        if year_now:
            problems += check_reports_sheet(exp, reports_part, db, str(year_now), practice)
            problems += check_expenses_sheet(exp, expenses_part, db, str(year_now), practice)
        setup_xml = exp.read(paths[SETUP]).decode("utf-8")
        if f'sqref="{L.sqref("AA6:AA505")}"' not in setup_xml:
            problems.append(f"Setup {L.c('AA')}: the students' currency dropdown is missing")
        for sheet in (RECORDS, SLIP):                    # 0.13: every NTD rule follows the students' currency
            if sheet in paths:
                before_n = len(NTD_RULE.findall(src.read(paths[sheet]).decode("utf-8"))) + \
                    follows_currency(src.read(paths[sheet]).decode("utf-8"), L)
                after = exp.read(paths[sheet]).decode("utf-8")
                if NTD_RULE.search(after) or follows_currency(after, L) != before_n:
                    problems.append(f"{sheet}: not every NTD formula follows the students' currency (Setup AA)")
                if L.full_name_mode and FULL_KEY.search(after):   # 0.15: students found by full name + teacher
                    problems.append(f"{sheet}: some formulas still find the student by nickname instead of full name")
        active_sq = re.escape(L.sqref("U6:U505"))
        if '"Yes,No"' in re.findall(rf'<dataValidation [^>]*sqref="{active_sq}"[^>]*>\s*<formula1>([^<]*)', setup_xml)[:1]:
            problems.append("students' Active dropdown has no Break (E1)")
    # typed values = the app
    cur, app = read_typed(export_path), app_data(db, practice, full_names=L.full_name_mode)
    rows = {norm(v[0]).lower(): r for r, v in cur["teachers"].items() if norm(v[0])}
    for t in app["tutors"]:
        r = rows.get(t["name"].lower())
        if r is None:
            problems.append("a tutor is missing in Setup A6:A55")
            continue
        for col, wanted in teacher_cells(t).items():
            if not same(col, cur["teachers"][r][col_number(col) - 1], wanted):
                problems.append(f"Setup {col}{r} differs from the app")
    pairs = {(norm(v[0]).lower(), norm(v[1]).lower()) for v in cur["pairs"].values() if norm(v[0])}
    for name, subject in app["pairs"]:
        if (name.lower(), subject.lower()) not in pairs:
            problems.append("a tutor's course is missing in Setup AQ:AR")
    placed = setup_rows(app["courses"], cur)          # 0.17: the same rows the export wrote
    for c in app["courses"]:
        if not placed.get(c["id"]):
            problems.append("a student's course is missing in Setup P6:P505")
            continue
        for r in placed[c["id"]]:
            for col, wanted in student_cells(c).items():
                if not same(col, cur["students"][r][col_number(col) - col_number("P")], wanted):
                    problems.append(f"Setup {col}{r} differs from the app")
            for key, col_n in L.person.items():        # 0.15: full name, WhatsApp, LINE ID (Setup Q:S)
                if c.get(key) and norm(cur["people"].get(r, {}).get(key)) != norm(c[key]):
                    problems.append(f"Setup {col_letter(col_n)}{r} differs from the app")
    rows = {(norm(v[0]).lower(), norm(v[1]).lower()): r for r, v in cur["rates"].items() if norm(v[0])}
    for rate in app["rates"]:
        r = rows.get((rate["subject"].lower(), rate["class_type"].lower()))
        if r is None or not all(same(c, cur["rates"][r][i], w) for i, (c, w) in enumerate(zip(
                ("AK", "AL", "AM", "AN"), (rate["subject"], rate["class_type"], rate["price"], rate["admin_fee"])))):
            problems.append(f"a course rate differs in Setup AK:AN (row {r})")
    for r, key in SETTING_CELLS.items():
        wanted = setting_value(key, app["settings"].get(key))
        if wanted is not None and not same("AC", cur["settings"].get(r), wanted):
            problems.append(f"Setup AC{r} differs from the app")
        elif wanted is None and key in CLEARABLE and norm(cur["settings"].get(r)):
            problems.append(f"Setup AC{r} should be empty, like the app")
    for r, (label, _what) in NEW_SETTINGS.items():
        if norm(cur["labels"][r][0]) != label:
            problems.append(f"Setup AB{r}: the label is missing")
    rows = {norm(v[0]).lower(): r for r, v in cur["accounts"].items() if norm(v[0])}
    for a in app["accounts"]:
        r = rows.get(a["name"].lower())
        if r is None or not all(w is None or same(c, cur["accounts"][r][i], w)
                                for i, (c, w) in enumerate(account_cells(a).items())):
            problems.append(f"a payment account differs in Setup AV:AZ (row {r})")
    if [norm(v) for v in cur["opening_head"]] != list(OPENING_HEAD):         # opening balances BH:BJ (0.10)
        problems.append("Setup BH5:BJ5: the opening balances header is missing")
    rows = {norm(v[0]).lower(): r for r, v in cur["opening"].items() if norm(v[0])}
    for a in app["accounts"]:
        r = rows.get(a["name"].lower())
        if r is None or [norm(x) for x in cur["opening"][r]] != [norm(x) for x in opening_cells(a)]:
            problems.append(f"an opening balance differs in Setup BH:BJ (row {r})")
    if [norm(v) for v in cur["hours_head"]] != list(HOURS_HEAD):             # teaching hours BB:BF (0.10)
        problems.append("Setup BB5:BF5: the teaching hours header is missing")
    got = [hours_from_cells(v) for v in cur["hours"].values()]
    want = [(h["tutor_name"], h["weekday"], h["start_time"], h["end_time"], h["tz"]) for h in app["hours"]]
    if [x for x in got if x] != want[:HOURS_LAST - HOURS_FIRST + 1]:
        problems.append(f"Setup BB6:BF105: {len([x for x in got if x])} teaching hours rows, the app has {len(want)}")
    for les in app["lessons"]:
        found = cur["app_ids"].get(les["id"], [])
        if len(found) != 1:
            problems.append(f"app lesson #{les['id']} is in the copy {len(found)} times (must be once)")
            continue
        cell = found[0]
        want = lesson_cells(les)
        if cur["areas"][cell["slot"]].lower() != (les["tutor_name"] or "").lower():
            problems.append(f"app lesson #{les['id']} is in another tutor's area")
        if cell["date"] != norm(want[F_DATE]) or cell["student"].lower() != les["student_name"].lower() \
                or cell["sessions"] != norm(want[F_SESSIONS]):
            problems.append(f"app lesson #{les['id']} differs (row {cell['row']})")
        for field in UPDATED_LATER:                               # a paid lesson: paid into, Received ✓, Received on
            if want[field] is not None and cell[field] != norm(want[field]):
                problems.append(f"app lesson #{les['id']}: payment not in the copy (row {cell['row']})")
                break
    old = sum(len(v) for v in before["app_ids"].values())
    if sum(len(v) for v in cur["app_ids"].values()) - old != len([x for x in app["lessons"]
                                                                   if x["id"] not in before["app_ids"]]):
        problems.append("the number of app lessons added does not match")
    year = None
    with zipfile.ZipFile(export_path) as exp:
        year = cached(Sheet(exp.read(sheet_paths(exp)[SETUP]).decode("utf-8")), "AC11")
    for p in app["pay_records"]:                     # bonuses / corrections: once each, the typed values
        if not year or not (p["day"] or "").startswith(str(year)):
            continue
        found = cur["pay_ids"].get(p["id"], [])
        if len(found) != 1:
            problems.append(f"app bonus / correction #{p['id']} is in the copy {len(found)} times (must be once)")
            continue
        want = pay_record_cells(p)
        if cur["areas"][found[0]["slot"]].lower() != (p["tutor_name"] or "").lower() or \
                any(found[0][f] != norm(want[f]) for f in PAY_RECORD_TYPED):
            problems.append(f"app bonus / correction #{p['id']} differs (row {found[0]['row']})")
    for s in app["salary"]:                          # salary payments: once each in RECORDS U:Z
        if not year or not s["month"].startswith(str(year)):
            continue
        found = cur["salary_ids"].get(s["id"], [])
        if len(found) != 1:
            problems.append(f"app salary payment #{s['id']} is in the copy {len(found)} times (must be once)")
            continue
        want = salary_cells(s, cur["months"])
        if any(found[0][c] != norm(want[c]) for c in SALARY_COLS):
            problems.append(f"app salary payment #{s['id']} differs (RECORDS row {found[0]['row']})")
    return problems


def _cells(xml: str) -> dict:
    """ref -> the cell's whole XML (to compare a sheet cell by cell)."""
    return {m.group(1): m.group(0) for m in re.finditer(r'<c r="([A-Z]+\d+)"[^>]*?(?:/>|>.*?</c>)', xml, re.S)}


def check_slip(before: str, after: str, app: dict, strings: list[str] | None = None,
               before_strings: list[str] | None = None, layout=None) -> list[str]:
    """The SLIP of the copy: the parts in the app's layout (order, hidden ones hidden), every cell moved intact (its
    formula pointing at the moved cells), the language cell with its dropdown and every printed text following it,
    the title from Setup AC19 / AC20, the new top lines from AC21 / AC22; nothing else changed."""
    from . import excel_slip as xs
    problems = []
    sb, sa = Sheet(before), Sheet(after)
    sb.shared, sa.shared = before_strings or [], strings or []        # a marker saved in Excel: shared strings
    pb, pa = xs.parts_now(sb), xs.parts_now(sa)
    texts = {"tagline": app["settings"].get("tagline"), "contact": app["settings"].get("contact_line")}
    order, n_shown = xs.wanted(app["layout"], texts)
    if sorted(pa, key=pa.get) != order:
        problems.append("SLIP: the parts are not in the order of the app's slip layout")
        return problems
    for i, p in enumerate(order):
        hidden = 'hidden="1"' in (sa.rows.get(pa[p]) or [""])[0]
        if hidden != (i >= n_shown):
            problems.append(f"SLIP row {pa[p]}: {'hidden' if hidden else 'shown'}, the layout says otherwise")
    canon_part = {r: p for p, r in xs.CANON.items()}

    def mapped(ref):                                      # a cell of the canonical slip -> where it is now
        col, row = re.match(r"([A-Z]+)(\d+)", ref).groups()
        return f"{col}{pa[canon_part[int(row)]]}"
    a = _cells(after)
    lang = a.get(LANG_REF, "")
    m = re.search(r"<v>(\d+)</v>", lang) if 't="s"' in lang else None   # saved in Excel: a shared string
    if m and strings and int(m.group(1)) < len(strings):
        lang = re.sub(r"<[^>]+>", "", strings[int(m.group(1))])
    if LANG_ID not in lang and LANG_EN not in lang:
        problems.append("SLIP H7: no language")
    if 'sqref="H7"' not in after:
        problems.append("SLIP H7: no language dropdown")
    language_refs = [r for r in list(SLIP_LABELS) + list(SLIP_SWAPS) + [SLIP_FOOTER[0]] if r != "B2"]
    for ref in language_refs:
        if IS_EN not in a.get(mapped(ref), ""):
            problems.append(f"SLIP {mapped(ref)}: does not follow the language")
    title = a.get(f"B{pa['title']}", "")
    ac = layout.c("AC") if layout else "AC"             # Setup's settings column in this workbook (0.15)
    if f"${ac}$19" not in title or f"${ac}$20" not in title or IS_EN not in title:
        problems.append(f"SLIP B{pa['title']}: the title does not come from Setup AC19 / AC20")
    for p, r in xs.NEW_PARTS.items():
        if f"${ac}${r}" not in a.get(f"B{pa[p]}", ""):
            problems.append(f"SLIP B{pa[p]}: the {p} line does not come from Setup AC{r}")
    # every other cell: moved intact (slip columns) or unchanged (A, H, ...)
    rowmap = {pb[p]: pa[p] for p in pb if p in pa}
    own = {mapped(r) for r in language_refs} | {f"B{pa['title']}", LANG_REF, SLIP_HELP[0], xs.MARKER_REF}
    no_style = lambda x: re.sub(r'\ss="\d+"', "", x or "")
    for m in xs.CELL.finditer(re.search(r"<sheetData>(.*)</sheetData>", before, re.S).group(1)):
        col, row, attrs, _, inner = m.group(1), int(m.group(2)), m.group(3), m.group(4), m.group(5)
        inner = inner if m.group(4) != "/>" else None
        if col in xs.SLIP_COLS:
            if row not in rowmap:
                continue                                  # an empty cell past the old slip's end
            ref = f"{col}{rowmap[row]}"
            want = xs.cell_xml(col, rowmap[row], attrs, inner, rowmap)
        else:
            ref, want = f"{col}{row}", m.group(0)
        if ref not in own and no_style(a.get(ref)) != no_style(want):
            problems.append(f"SLIP {ref}: changed (must stay the same)")
    if dropdown_count(after) - dropdown_count(before) not in (0, 1):
        problems.append("SLIP: dropdowns changed")
    return problems


def money_cells_rate_aware(exp: zipfile.ZipFile, part: str | None, db, year, practice: bool, layout) -> list[str]:
    """check_money_sheet, tolerant of the NTD exchange rate only. A month cell of CAPY FINANCE holds the figure
    Excel (or the app) last worked out for it, at that day's rate; Excel works it out again with the current rate when
    the copy is opened. So a month whose figure equals the app's at the rate of a recent day, or at the workbook's own
    rate (Setup "Rate", AC16 / AF16), is right; any other difference is still a problem (found 30 Nov 2026: November
    off by 718 = 800 NTD x the rate change of one day)."""
    from .money import current_rate
    numbers = money_numbers(db, year, practice)
    problems = check_money_sheet(exp, part, numbers)
    if not any("differs from the app" in p for p in problems):
        return problems
    rates = {r["idr_per_ntd"] for r in db.all("SELECT idr_per_ntd FROM rates ORDER BY day DESC LIMIT 8")}
    own = cached(SetupView(Sheet(exp.read(sheet_paths(exp)[SETUP]).decode("utf-8")), layout), "AC16")
    rates = {float(x) for x in rates | ({own} if own else set()) if x} - {current_rate(db, fetch=False)["idr_per_ntd"]}
    others = [money_numbers(db, year, practice, rate) for rate in sorted(rates)]
    return check_money_sheet(exp, part, numbers, others)


def check_money_sheet(exp: zipfile.ZipFile, part: str | None, numbers: dict, others: list | None = None) -> list[str]:
    """CAPY FINANCE in the copy: once in the workbook, its month lines worked out by formulas whose starting
    values are the app's numbers, every student of the year listed once. others: the app's numbers at other NTD rates
    (see money_cells_rate_aware); a month line may equal any of them."""
    from . import excel_money as xm
    if not part or part not in exp.namelist():
        return [f"{xm.SHEET}: the sheet is missing"]
    wb = exp.read("xl/workbook.xml").decode("utf-8")
    if wb.count(f'name="{xm.SHEET}"') != 1 or f'name="{xm.OLD_SHEET}"' in wb:
        return [f"{xm.SHEET}: not exactly once in the workbook (or the old CAPY BILLED MONEY is still there)"]
    xml = exp.read(part).decode("utf-8")
    cells = {m.group(1): m.group(0) for m in re.finditer(r'<c r="([A-Z]+\d+)"[^>]*?(?:/>|>.*?</c>)', xml, re.S)}
    import html
    label = lambda ref: html.unescape(re.sub(r"<[^>]+>", "", cells.get(ref, "")))     # e.g. "&amp;" -> "&"
    rows = {label(ref): int(ref[1:]) for ref in cells if ref.startswith("A") and ref[1:].isdigit()}
    problems = []
    table, months = numbers["year_money"]["table"], numbers["year_money"]["months"]
    for key in ("billed", "pay", "bonus", "kept"):
        r = rows.get(xm.TEXTS["lines"][key])
        if not r:
            problems.append(f"{xm.SHEET}: the line '{xm.TEXTS['lines'][key]}' is missing")
            continue
        for m in range(12):
            cell = cells.get(f"{xm.col(m + 2)}{r}", "")
            v = re.search(r"<v>([^<]*)</v>", cell)
            got = float(v.group(1) if v else 0)
            if all(abs(got - n["year_money"]["table"][months[m]][key]) > 1 for n in [numbers, *(others or [])]):
                problems.append(f"{xm.SHEET} {xm.col(m + 2)}{r}: differs from the app")
    for key in ("received", "owed"):
        r = rows.get(xm.TEXTS["lines"][key])
        if not r or "<f" not in cells.get(f"B{r}", ""):
            problems.append(f"{xm.SHEET}: the line '{xm.TEXTS['lines'][key]}' has no formula")
    ex = numbers.get("expenses")                        # part 8 (0.10): expenses and net income, formulas
    if ex is not None:
        for key, field in (("expenses", "spent"), ("net_income", "net")):
            r = rows.get(xm.TEXTS[key])
            if not r:
                problems.append(f"{xm.SHEET}: the line '{xm.TEXTS[key]}' is missing")
                continue
            for m in range(12):
                cell = cells.get(f"{xm.col(m + 2)}{r}", "")
                v = re.search(r"<v>([^<]*)</v>", cell)
                got = float(v.group(1) if v else 0)
                if "<f>" not in cell or all(abs(got - n["expenses"][field][months[m]]) > 1
                                            for n in [numbers, *(others or [])] if n.get("expenses") is not None):
                    problems.append(f"{xm.SHEET} {xm.col(m + 2)}{r}: differs from the app")
    names = {p["name"] for p in numbers["students"]}
    band = rows.get(xm.TEXTS["s_student"].format(year=numbers["year"]))
    start = band + 1 if band else None                  # the header row under the "PER STUDENT" band
    listed = [label(f"A{r}") for r in range(start + 1, start + 1 + len(names))] if start else []
    if sorted(listed) != sorted(names):
        problems.append(f"{xm.SHEET}: the students of the year are not listed once each")
    return problems


def check_reports_sheet(exp: zipfile.ZipFile, part: str | None, db, year: str, practice: bool = False) -> list[str]:
    """CAPY LESSON REPORTS in the copy: once in the workbook, every reported lesson of the year once (by date and
    student), the header row."""
    import html
    from . import excel_reports as xr
    from .excel_money import serial as day_serial
    if not part or part not in exp.namelist():
        return [f"{xr.SHEET}: the sheet is missing"]
    if exp.read("xl/workbook.xml").decode("utf-8").count(f'name="{xr.SHEET}"') != 1:
        return [f"{xr.SHEET}: not exactly once in the workbook"]
    xml = exp.read(part).decode("utf-8")
    cells = {m.group(1): m.group(0) for m in re.finditer(r'<c r="([A-Z]+\d+)"[^>]*?(?:/>|>.*?</c>)', xml, re.S)}
    text = lambda ref: html.unescape(re.sub(r"<[^>]+>", "", cells.get(ref, "")))
    if [text(f"{xr.col(i)}{xr.HEAD_ROW}") for i in range(1, len(xr.COLS) + 1)] != [n for n, _ in xr.COLS]:
        return [f"{xr.SHEET}: the header row is not right"]
    want = sorted((day_serial(r["day"]), r["student"] or "") for r in xr.reports(db, year, practice))
    got = []
    r = xr.HEAD_ROW + 1
    while f"A{r}" in cells and re.search(r"<v>(\d+)</v>", cells[f"A{r}"]):
        got.append((int(re.search(r"<v>(\d+)</v>", cells[f"A{r}"]).group(1)), text(f"C{r}")))
        r += 1
    if sorted(got) != want:
        return [f"{xr.SHEET}: {len(got)} lesson reports, the app has {len(want)}"]
    # the per student per month part (0.11): once per student and month, with its formulas
    per = xr.months(db, xr.reports(db, year, practice))
    title = next((int(ref[1:]) for ref in cells if ref.startswith("A") and text(ref) == xr.MONTH_TITLE), None)
    if per:
        if not title:
            return [f"{xr.SHEET}: the part '{xr.MONTH_TITLE}' is missing"]
        lines = [r for r in range(title + 2, title + 2 + len(per)) if "COUNTIFS" in cells.get(f"C{r}", "")]
        if len(lines) != len(per) or [text(f"A{r}") for r in lines] != [x["student"] for x in per]:
            return [f"{xr.SHEET}: {len(lines)} student-month lines, the app has {len(per)}"]
    # 0.12 Learning: every syllabus unit once (formula Taught this year, Done), each course's progress (formulas),
    # every task of the year once with its score and the course average formula
    def part_lines(title_text, count, column, needle):
        title_row = next((int(ref[1:]) for ref in cells if ref.startswith("A") and text(ref) == title_text), None)
        if not title_row:
            return None
        return [r for r in range(title_row + 2, title_row + 2 + count) if needle in cells.get(f"{column}{r}", "")]
    units = xr.syllabus(db, year, practice)
    if units:
        lines = part_lines(xr.UNITS_TITLE, len(units), "H", "IF(")
        if lines is None:
            return [f"{xr.SHEET}: the part '{xr.UNITS_TITLE}' is missing"]
        if [(text(f"A{r}"), text(f"E{r}")) for r in lines] != [(u["student"], u["title"]) for u in units]:
            return [f"{xr.SHEET}: {len(lines)} syllabus units, the app has {len(units)}"]
        bad = [u["title"] for r, u in zip(lines, units) if ("<v>Done</v>" in cells[f"H{r}"]) != u["app_done"]]
        if bad:
            return [f"{xr.SHEET}: {len(bad)} syllabus units are not done like in the app"]
        n_courses = len({(u["student"], u["tutor"], u["subject"]) for u in units})
        lines = part_lines(xr.PROGRESS_TITLE, n_courses, "D", "COUNTIFS")
        if not lines or len(lines) != n_courses:
            return [f"{xr.SHEET}: the part '{xr.PROGRESS_TITLE}' does not have one line per course"]
    tasks = xr.task_rows(db, year, practice)
    if tasks:
        lines = part_lines(xr.TASKS_TITLE, len(tasks), "I", "AVERAGEIFS")
        if lines is None:
            return [f"{xr.SHEET}: the part '{xr.TASKS_TITLE}' is missing"]
        if [(text(f"A{r}"), text(f"D{r}")) for r in lines] != [(k["student"] or "", k["title"]) for k in tasks]:
            return [f"{xr.SHEET}: {len(lines)} tasks, the app has {len(tasks)}"]
    return []


def check_expenses_sheet(exp: zipfile.ZipFile, part: str | None, db, year: str, practice: bool = False) -> list[str]:
    """CAPY EXPENSES in the copy: once in the workbook, the header, every expense of the year once (its App mark,
    date and amount), the dropdowns for category and account, the Amount IDR formula on every row."""
    import html
    from . import excel_expenses as xe
    from .excel_money import serial as day_serial
    from .expenses import rows as expense_rows
    from .money import current_rate
    if not part or part not in exp.namelist():
        return [f"{xe.SHEET}: the sheet is missing"]
    if exp.read("xl/workbook.xml").decode("utf-8").count(f'name="{xe.SHEET}"') != 1:
        return [f"{xe.SHEET}: not exactly once in the workbook"]
    xml = exp.read(part).decode("utf-8")
    cells = {m.group(1): m.group(0) for m in re.finditer(r'<c r="([A-Z]+\d+)"[^>]*?(?:/>|>.*?</c>)', xml, re.S)}
    text = lambda ref: html.unescape(re.sub(r"<f>.*?</f>|<[^>]+>", "", cells.get(ref, "")))
    value = lambda ref: (re.search(r"<v>([^<]*)</v>", cells.get(ref, "")) or [None, ""])[1]
    problems = []
    if [text(f"{xe.col(i)}{xe.HEAD_ROW}") for i in range(1, len(xe.COLS) + 1)] != [n for n, _ in xe.COLS]:
        problems.append(f"{xe.SHEET}: the header row is not right")
    want = {e["id"]: e for e in expense_rows(db, year, current_rate(db, fetch=False)["idr_per_ntd"], not practice)}
    found: dict[int, list] = {}
    for r in range(xe.FIRST, xe.LAST + 1):
        m = re.search(rf"{xe.MARK}(\d+)", text(f"H{r}"))
        if m:
            found.setdefault(int(m.group(1)), []).append(r)
        if "<f>" not in cells.get(f"G{r}", ""):
            problems.append(f"{xe.SHEET} G{r}: no Amount IDR formula")
            break
    for eid, e in want.items():
        rows = found.get(eid, [])
        if len(rows) != 1:
            problems.append(f"{xe.SHEET}: app expense #{eid} is there {len(rows)} times (must be once)")
            continue
        r = rows[0]
        if value(f"A{r}") != str(day_serial(e["day"])) or value(f"D{r}") != str(e["amount"]) \
                or text(f"B{r}") != e["category"]:
            problems.append(f"{xe.SHEET} row {r}: app expense #{eid} differs")
    if set(found) - set(want):
        problems.append(f"{xe.SHEET}: {len(set(found) - set(want))} expenses the app does not have")
    if f'sqref="B{xe.FIRST}:B{xe.LAST}"' not in xml or f'sqref="E{xe.FIRST}:E{xe.LAST}"' not in xml:
        problems.append(f"{xe.SHEET}: the category / account dropdowns are missing")
    return problems


def check_slip_parts(exp: zipfile.ZipFile, sheet_path: str, slip_xml: str, app: dict) -> list[str]:
    """The slip's print area and logo in the copy: printed up to its last shown row; the logo on the title's row,
    in the layout's place, hidden when 'no logo', and the app's picture."""
    from . import excel_slip as xs
    problems = []
    lay = app["layout"]
    sheet = Sheet(slip_xml)
    sheet.shared = shared_strings(exp)
    rows = xs.parts_now(sheet)
    texts = {"tagline": app["settings"].get("tagline"), "contact": app["settings"].get("contact_line")}
    order, n_shown = xs.wanted(lay, texts)
    last = xs.FIRST + n_shown - 1
    wb = exp.read("xl/workbook.xml").decode("utf-8")
    if "'CAPYCOURSE SLIP'!$B$2:$F$" in wb and f"'CAPYCOURSE SLIP'!$B$2:$F${last}<" not in wb:
        problems.append(f"SLIP: the print area does not end at row {last}")
    found = xs.drawing_path(set(exp.namelist()), exp.read, sheet_path)
    if not found or found[0] not in exp.namelist():
        return problems
    corner = xs.logo_corner(exp.read(found[0]).decode("utf-8"))
    want_col = (xs.LOGO_LEFT if lay["logo"] == "left" else xs.LOGO_RIGHT)[0]
    if not corner or corner[1] != rows["title"] - 1 or corner[0] != want_col:
        problems.append("SLIP: the logo is not in the layout's place")
    elif corner[2] != (lay["logo"] == "off"):
        problems.append("SLIP: the logo is shown / hidden against the layout")
    logo = app.get("logo")
    if logo:
        target = xs.image_target(exp.read(found[1]).decode("utf-8"))
        path = xs.resolve(found[0], target) if target else None
        if not path or path not in exp.namelist() or exp.read(path) != logo["bytes"]:
            problems.append("SLIP: the logo is not the app's logo")
    return problems
