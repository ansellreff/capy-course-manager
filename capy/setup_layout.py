"""CAPYCOURSE SETUP's column layout (owner, 29 Nov 2026: three columns inserted right after P, the student:
Full name, WA Number, LINE ID). The app's code keeps the workbook's original letters (P student, Q teacher … AC
settings, AV accounts …); this layout shifts every Setup column right of P by the number of columns inserted there,
found from the header row (row 5: where "Teacher (the tag)" now is), and knows where the person columns are. A
workbook without the insert has offset 0, so nothing changes for it."""
import re

HEADER_ROW = 5
TEACHER_HEAD = "teacher (the tag)"
PERSON_HEADS = {"full_name": ("full name",), "phone": ("wa number", "wa", "whatsapp"), "line_id": ("line id", "line")}
SETUP_REF = re.compile(r"'CAPYCOURSE SETUP'!(\$?)([A-Z]{1,3})(\$?)(\d+)(?::(\$?)([A-Z]{1,3})(\$?)(\d+))?")


def col_number(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def col_letter(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


class Layout:
    def __init__(self, headers: dict[int, str] | None = None):
        """headers: column number -> the text in Setup row 5."""
        headers = headers or {}
        teacher = next((c for c, h in sorted(headers.items()) if str(h or "").strip().casefold() == TEACHER_HEAD), 17)
        self.offset = max(0, teacher - 17)
        self.person: dict[str, int] = {}                  # full_name / phone / line_id -> column number
        for c in range(17, 17 + self.offset):
            h = str(headers.get(c) or "").strip().casefold()
            for key, words in PERSON_HEADS.items():
                if key not in self.person and any(h == w or h.startswith(w + " ") for w in words):
                    self.person[key] = c
                    break

    @property
    def full_name_mode(self) -> bool:
        """The workbook has a Full name column: students are written and found by full name (owner, 29 Nov 2026)."""
        return "full_name" in self.person

    def n(self, col: int) -> int:
        return col + self.offset if col > 16 else col

    def c(self, letters: str) -> str:
        return col_letter(self.n(col_number(letters)))

    def ref(self, ref: str) -> str:
        """'AC7' -> 'AF7' (a cell of the original layout -> this workbook)."""
        m = re.fullmatch(r"\$?([A-Z]{1,3})\$?(\d+)", ref)
        return f"{self.c(m.group(1))}{m.group(2)}" if m else ref

    def sqref(self, text: str) -> str:
        """'U6:U505 X6:X10' -> each part moved."""
        return " ".join(":".join(self.ref(p) for p in part.split(":")) for part in text.split())

    def formula(self, text: str) -> str:
        """Every 'CAPYCOURSE SETUP'!A1 / A1:B2 reference in a formula the app writes, moved to this workbook."""
        if not self.offset:
            return text

        def move(m):
            out = f"'CAPYCOURSE SETUP'!{m.group(1)}{self.c(m.group(2))}{m.group(3)}{m.group(4)}"
            if m.group(6):
                out += f":{m.group(5)}{self.c(m.group(6))}{m.group(7)}{m.group(8)}"
            return out
        return SETUP_REF.sub(move, text)

    def person_letter(self, key: str) -> str | None:
        return col_letter(self.person[key]) if key in self.person else None


def from_cells(row5) -> Layout:
    """From the values of Setup row 5 (a list starting at column A)."""
    return Layout({i: v for i, v in enumerate(row5, start=1) if v not in (None, "")})


# CAPYCOURSE RECORDS' SALARY PAYMENTS table (owner, 30 Nov 2026: a column "Slip number" right after Paid from, Y).
# U Teacher, V Month, W Paid on, X Amount, Y Paid from stay; Note (was Z) and Entered by (was AE) are found by their
# header in row 5, so the table works with and without the Slip number column. The app keeps the original letters
# (U..Z, AE) as names, like Setup's Layout.
SALARY_FIRST, SALARY_LAST = 21, 32                       # U .. AF: where the table's headers are looked for
SLIP_HEAD = "Slip number (automatic)"


def salary_columns(row5_u_to_af) -> dict[str, str]:
    """The values of RECORDS U5:AF5 -> {original letter: this workbook's letter} for U, V, W, X, Y, Z (Note), AE
    (Entered by), plus "slip" (the Slip number column, or None)."""
    out = {c: c for c in ("U", "V", "W", "X", "Y", "Z", "AE")}
    out["slip"] = None
    for n, v in enumerate(row5_u_to_af, start=SALARY_FIRST):
        h = " ".join(str(v or "").split()).casefold()
        if h.startswith("slip n"):
            out["slip"] = col_letter(n)
        elif h == "note":
            out["Z"] = col_letter(n)
        elif h.startswith("entered by"):
            out["AE"] = col_letter(n)
    return out
