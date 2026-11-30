"""The Excel copy's CAPYCOURSE SLIP follows the app's slip layout (owner, 27 Nov 2026: every change also in the
Excel): the same order of the parts, the hidden parts hidden, the logo (picture, place, size), the brand colour and
the titles. Done inside the file (never re-saved by a library), on the copy only.

How: the slip's rows B:G are grouped in parts (the canonical slip of the owner's workbook: title row 2, school 3,
courses 4, number 5, ... footer 52). The parts are written again from row 2 in the layout's order: the shown ones
first, the hidden ones after the printed area, hidden. Column A and H (the teacher / month / language choices, H3,
H4, H7, the helpers) stay on their rows; formulas that point at moved slip cells are moved with them (e.g. D12 ->
F40, SUM(D15:D39)). Cell H100 remembers the rows, so a copy of a copy is arranged again correctly.
"""
import posixpath
import re

SETUP_Q = "'CAPYCOURSE SETUP'!"
MARKER_REF, MARK = "H100", "App slip rows (do not change): "
FIRST = 2
SLIP_COLS = "BCDEFG"
HEADER = ("title", "school", "tagline", "contact", "courses", "number", "line", "gap")
HEADER_TEXT = ("title", "school", "tagline", "contact", "courses", "number")     # rows with the top's texts
BLOCK_ROWS = {"tutor": (8, 3), "course": (11, 3), "table": (14, 28), "bank": (42, 3), "sign": (45, 7),
              "footer": (52, 1)}
CANON = {"title": 2, "school": 3, "courses": 4, "number": 5, "line": 6, "gap": 7,
         **{f"{b}:{i}": first + i for b, (first, n) in BLOCK_ROWS.items() for i in range(n)}}
NEW_PARTS = {"tagline": 21, "contact": 22}       # rows the app adds to the top: Setup AC21 / AC22
TITLE_CELLS = (19, 20)                            # Setup AC19 (Indonesian), AC20 (English)
LOGO_RIGHT, LOGO_LEFT = (5, 355600), (1, 0)       # the logo's corner: column F + 0.37 in (Excel), or column B
LOGO_EMU = 1016000                                # the Excel's logo: 1.11 in
LOGO_SCALE = {"s": 0.7, "m": 1.0, "l": 1.3}
COLORED_TABLE_PARTS = ("table:0", "table:26", "table:27")       # header row 14, totals rows 40 and 41


# ---------------------------------------------------------------- which part is on which row

def marker_text(slip) -> str:
    """The marker's text. A copy saved in Excel keeps it in the shared strings (slip.shared, set by the export), so it
    is read from there too (found 29 Nov 2026: otherwise a copy of a copy added the tagline rows twice)."""
    c = slip.cell(MARKER_REF)
    if not c:
        return ""
    if 't="s"' in c[0]:
        v = re.search(r"<v>(\d+)</v>", c[1] or "")
        strings = getattr(slip, "shared", None) or []
        if v and int(v.group(1)) < len(strings):
            return re.sub(r"<[^>]+>", "", strings[int(v.group(1))])
    return re.sub(r"<[^>]+>", "", c[1] or "")


def setup_cell(slip, col: str, row: int) -> str:
    """'CAPYCOURSE SETUP'!$AC$21, moved by the workbook's Setup layout (slip.layout, 0.15)."""
    layout = getattr(slip, "layout", None)
    return f"{SETUP_Q}${layout.c(col) if layout else col}${row}"


def parts_now(slip) -> dict[str, int]:
    """part -> row of the slip as it is: from the marker (a copy the app arranged), else the canonical slip."""
    text = marker_text(slip)
    if MARK in text:
        names = text.split(MARK, 1)[1].split(";")[0].split(",")
        return {p: FIRST + i for i, p in enumerate(names) if p}
    return dict(CANON)


def styles_map(slip) -> dict[int, int]:
    """The marker's 'new style -> original style' list (styles the app made for the colour / the logo on the left)."""
    text = marker_text(slip)
    m = re.search(r";styles=([\d:,]*)", text)
    return {int(a): int(b) for a, b in (x.split(":") for x in m.group(1).split(",") if ":" in x)} if m else {}


def wanted(layout: dict, texts: dict) -> tuple[list[str], int]:
    """The parts top to bottom (shown first, then the hidden ones) and how many are shown."""
    shown, hidden = [], []
    for block in layout["order"]:
        if block == "header":
            for p in HEADER:
                on = True if p in ("title", "line", "gap") else layout["parts"].get(p, True)
                if p in NEW_PARTS:
                    on = on and bool(texts.get(p))
                (shown if on else hidden).append(p)
            continue
        names = [f"{block}:{i}" for i in range(BLOCK_ROWS[block][1])]
        (shown if layout["shown"].get(block, True) else hidden).extend(names)
    return shown + hidden, len(shown)


# ---------------------------------------------------------------- moving references

REF = re.compile(r"(?<![A-Za-z0-9_.!'$\]:])(\$?)([A-Z]{1,3})(\$?)(\d+)(?::(\$?)([A-Z]{1,3})(\$?)(\d+))?(?![A-Za-z0-9_(!])")


def translate(formula: str, rowmap: dict[int, int]) -> str:
    """References to this sheet's slip cells (columns B:G) follow their rows; text in quotes and references to other
    sheets ('Sheet'!A1) stay."""
    def one(m):
        a1, c1, a2, r1, b1, c2, b2, r2 = m.groups()
        if c1[0] not in SLIP_COLS or len(c1) > 1:
            return m.group(0)
        out = f"{a1}{c1}{a2}{rowmap.get(int(r1), int(r1))}"
        if c2:
            out += f":{b1}{c2}{b2}{rowmap.get(int(r2), int(r2))}"
        return out
    parts = formula.split('"')
    return '"'.join(REF.sub(one, p) if i % 2 == 0 else p for i, p in enumerate(parts))


def translate_range(sqref: str, rowmap: dict[int, int]) -> str:
    return " ".join(translate(x, rowmap) for x in sqref.split())


CELL = re.compile(r'<c r="([A-Z]+)(\d+)"([^>]*?)(/>|>(.*?)</c>)', re.S)


def cells_of(inner: str | None) -> list[tuple]:
    """(column, attributes, inner or None) of every cell of a row."""
    return [(m.group(1), m.group(3), m.group(5) if m.group(4) != "/>" else None) for m in CELL.finditer(inner or "")]


def cell_xml(col: str, row: int, attrs: str, inner: str | None, rowmap: dict[int, int]) -> str:
    """A cell on its new row: its formula (and an array formula's range) moved with the slip."""
    if inner is not None and "<f" in inner:
        def fix(m):
            head = re.sub(r'ref="([^"]+)"', lambda r: f'ref="{translate_range(r.group(1), rowmap)}"', m.group(1))
            return f"{head}{translate(m.group(2), rowmap)}</f>"
        inner = re.sub(r"(<f[^>]*>)(.*?)</f>", fix, inner, flags=re.S)
    return f'<c r="{col}{row}"{attrs}/>' if inner is None else f'<c r="{col}{row}"{attrs}>{inner}</c>'


def col_key(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + ord(ch) - 64
    return n


# ---------------------------------------------------------------- arranging the slip

def arrange(slip, layout: dict, texts: dict, report: dict) -> dict:
    """Write the slip's parts in the layout's order. Returns {"rows": part -> row, "shown": n, "last_shown",
    "last", "rowmap"}."""
    now = parts_now(slip)
    order, n_shown = wanted(layout, texts)
    new_row = {p: FIRST + i for i, p in enumerate(order)}
    rowmap = {now[p]: new_row[p] for p in order if p in now}
    template = now.get("number", CANON["number"])           # the look of a new top line: like the slip number
    old = {r: (attrs, cells_of(inner)) for r, (attrs, inner) in slip.rows.items()}
    area = set(new_row.values()) | set(rowmap)
    part_at = {r: p for p, r in new_row.items()}
    for r in sorted(area):
        attrs_other, other_cells = old.get(r, ("", []))
        keep = [(c, a, i) for c, a, i in other_cells if c not in SLIP_COLS]        # A, H, ...: stay on their row
        p = part_at.get(r)
        if p is None:                                        # a row past the slip's end: nothing of the slip left
            src_attrs, moved = attrs_other, []
        elif p in now:
            src_attrs, src_cells = old.get(now[p], ("", []))
            moved = [(c, a, i) for c, a, i in src_cells if c in SLIP_COLS]
        else:                                                # a new top line (tagline / contact): Setup AC21 / AC22
            src_attrs, src_cells = old.get(template, ("", []))
            moved = []
            for c, a, i in src_cells:
                if c not in SLIP_COLS:
                    continue
                a = re.sub(r'\s(?:t|cm|vm)="[^"]*"', "", a)
                if c == "B":
                    f = f"{setup_cell(slip, 'AC', NEW_PARTS[p])}&amp;\"\""
                    moved.append((c, a + ' t="str"', f"<f>{f}</f><v></v>"))
                else:
                    moved.append((c, a, None))
        attrs = re.sub(r'\s(?:hidden|spans)="[^"]*"', "", src_attrs)
        if p is not None and p in order and order.index(p) >= n_shown:
            attrs += ' hidden="1"'
        cells = sorted(keep + moved, key=lambda x: col_key(x[0]))
        inner = "".join(cell_xml(c, r, a, i, rowmap) for c, a, i in cells)
        slip.rows[r] = [attrs, inner if cells else None]
        slip.changed.add(r)
    # merged cells, the conditional format, the "automatic slip" check: they move with the slip
    def merge(m):
        ref = m.group(1)
        return f'<mergeCell ref="{translate_range(ref, rowmap)}"/>'
    tail = re.sub(r'<mergeCell ref="([^"]+)"/>', merge, slip.tail)
    for p in NEW_PARTS:
        if p not in now:
            tail = tail.replace("</mergeCells>", f'<mergeCell ref="B{new_row[p]}:D{new_row[p]}"/></mergeCells>')
    tail = re.sub(r'<mergeCells count="\d+">', lambda m: f'<mergeCells count="{tail.count("<mergeCell ")}">', tail)
    tail = re.sub(r'(<conditionalFormatting[^>]*sqref=")([^"]+)(")',
                  lambda m: m.group(1) + translate_range(m.group(2), rowmap) + m.group(3), tail)
    tail = re.sub(r"(<cfRule[^>]*>\s*<formula>)(.*?)(</formula>)",
                  lambda m: m.group(1) + translate(m.group(2), rowmap) + m.group(3), tail, flags=re.S)
    last = FIRST + len(order) - 1
    tail = re.sub(r'sqref="B2:F\d+', f'sqref="B2:F{last}', tail)
    slip.tail = tail
    # the marker: which part is on which row (not printed)
    slip.set(MARKER_REF, MARK + ",".join(order), style="")
    report["slip_rows"] = len(order)
    return {"rows": new_row, "shown": n_shown, "last_shown": FIRST + n_shown - 1, "last": last, "rowmap": rowmap,
            "order": order}


def set_texts(slip, rows: dict):
    """The title follows SLIP H7 and comes from Setup AC19 / AC20 (the app's slip title, or the Excel's words)."""
    ind, eng = (setup_cell(slip, "AC", r) for r in TITLE_CELLS)
    formula = (f'IF($H$7="English",IF({eng}="","TUTOR SALARY SLIP",{eng}),'
               f'IF({ind}="","SLIP GAJI TUTOR",{ind}))')
    slip.set_formula(f"B{rows['title']}", formula, "SLIP GAJI TUTOR")


# ---------------------------------------------------------------- styles: brand colour, the logo on the left

def _list(styles: str, tag: str, item: str) -> tuple[re.Match, list[str]]:
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", styles, re.S)
    items = re.findall(rf"<{item}\b[^>]*?/>|<{item}\b[^>]*?>.*?</{item}>", m.group(1), re.S)
    return m, items


def _put(styles: str, tag: str, item_xml: str, item: str) -> tuple[str, int]:
    """The index of `item_xml` in the list (added at its end when new)."""
    m, items = _list(styles, tag, item)
    if item_xml in items:
        return styles, items.index(item_xml)
    body = m.group(1) + item_xml
    head = re.sub(r'count="\d+"', f'count="{len(items) + 1}"', styles[m.start():m.start(1)])
    return styles[:m.start()] + head + body + styles[m.end(1):], len(items)


def clone(styles: str, xf_id: int, color: str | None = None, fill: str | None = None,
          right: bool = False) -> tuple[str, int]:
    """A copy of cell style xf_id with another font colour, a solid fill, or right alignment."""
    _, xfs = _list(styles, "cellXfs", "xf")
    xf = xfs[xf_id]
    if color:
        _, fonts = _list(styles, "fonts", "font")
        font = fonts[int(re.search(r'fontId="(\d+)"', xf).group(1))]
        font = re.sub(r"<color [^>]*/>", "", font).replace("</font>", "").replace("<font/>", "<font>")
        # the colour goes before the font's name (the order Excel expects: b, i, sz, color, name, ...)
        at = font.find("<name ")
        font = (font[:at] + f'<color rgb="FF{color}"/>' + font[at:] if at > 0 else font + f'<color rgb="FF{color}"/>') \
            + "</font>"
        styles, fid = _put(styles, "fonts", font, "font")
        xf = re.sub(r'fontId="\d+"', f'fontId="{fid}"', xf)
        xf = xf if "applyFont=" in xf else xf.replace("<xf ", '<xf applyFont="1" ', 1)
    if fill:
        styles, fill_id = _put(styles, "fills", f'<fill><patternFill patternType="solid"><fgColor rgb="FF{fill}"/>'
                                                f'<bgColor indexed="64"/></patternFill></fill>', "fill")
        xf = re.sub(r'fillId="\d+"', f'fillId="{fill_id}"', xf)
        xf = xf if "applyFill=" in xf else xf.replace("<xf ", '<xf applyFill="1" ', 1)
    if right:
        if "<alignment" in xf:
            xf = re.sub(r'\shorizontal="[^"]*"', "", xf)
            xf = xf.replace("<alignment", '<alignment horizontal="right"', 1)
        elif xf.endswith("/>"):
            xf = xf[:-2] + '><alignment horizontal="right"/></xf>'
        else:
            xf = xf.replace("</xf>", '<alignment horizontal="right"/></xf>')
        xf = xf if "applyAlignment=" in xf else xf.replace("<xf ", '<xf applyAlignment="1" ', 1)
    return _put(styles, "cellXfs", xf, "xf")


def restyle(slip, styles: str, layout: dict, placed: dict, color_rgb: tuple[str, str]) -> str:
    """The slip's look: back to its own styles first (a copy of a copy), then the brand colour (title and table
    header / totals) and, with the logo on the left, the top's texts on the right."""
    back = styles_map(slip)
    made = {}

    def style_of(col, row):
        """The cell's style number (0, Excel's default, when it has none); None when there is no cell."""
        c = slip.cell(f"{col}{row}")
        if not c:
            return None
        m = re.search(r'\ss="(\d+)"', c[0])
        return int(m.group(1)) if m else 0

    def set_style(col, row, new):
        c = slip.cell(f"{col}{row}")
        if not c:
            return
        attrs = re.sub(r'\ss="\d+"', f' s="{new}"', c[0]) if ' s="' in c[0] else c[0] + f' s="{new}"'
        r = slip.rows[row]
        r[1] = re.sub(rf'<c r="{col}{row}"[^>]*?(/>|>)', lambda m: f'<c r="{col}{row}"{attrs}{m.group(1)}', r[1],
                      count=1)
        slip.changed.add(row)
    rows = placed["rows"]
    for row in rows.values():                               # 1. back to the slip's own styles
        for col in SLIP_COLS:
            s = style_of(col, row)
            if s is not None and s in back:
                set_style(col, row, back[s])
    targets: dict[tuple, dict] = {}                         # (column, row) -> every change of that cell
    if layout["color"]:
        targets.setdefault(("B", rows["title"]), {})["color"] = color_rgb[0]
        for p in COLORED_TABLE_PARTS:
            for c in "BCDEF":
                targets.setdefault((c, rows[p]), {})["fill"] = color_rgb[1]
    if layout["logo"] == "left":
        for p in HEADER_TEXT:
            if p in rows:
                targets.setdefault(("B", rows[p]), {})["right"] = True
    for (col, row), change in targets.items():
        s = style_of(col, row)
        if s is None:
            continue
        key = (s, tuple(sorted(change.items())))
        if key not in made:
            styles, made[key] = clone(styles, s, change.get("color"), change.get("fill"), change.get("right", False))
            if made[key] != s:
                back[made[key]] = s
        set_style(col, row, made[key])
    # header texts across B:F when the logo is on the left (the text stands on the right, away from the logo)
    head_rows = {rows[p] for p in HEADER_TEXT if p in rows}
    def widen(m):
        a, b = m.group(1), m.group(2)
        ra, rb = int(re.sub(r"\D", "", a)), int(re.sub(r"\D", "", b))
        if ra == rb and ra in head_rows and a.startswith("B") and b[0] in "DF":
            return f'<mergeCell ref="{a}:{"F" if layout["logo"] == "left" else "D"}{rb}"/>'
        return m.group(0)
    slip.tail = re.sub(r'<mergeCell ref="([A-Z]+\d+):([A-Z]+\d+)"/>', widen, slip.tail)
    # the marker keeps which styles are the app's (to undo them in a later copy)
    used = {s: o for s, o in back.items() if s != o}
    text = marker_text(slip).split(";styles=")[0] or MARK
    slip.set(MARKER_REF, text + ";styles=" + ",".join(f"{a}:{b}" for a, b in sorted(used.items())), style="")
    return styles


# ---------------------------------------------------------------- the logo picture and the print area

def resolve(part: str, target: str) -> str:
    """A relationship's target -> the part's name in the zip ('../media/x.png' next to a part, or '/xl/media/x.png')."""
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


def rels_of(part: str) -> str:
    return posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")


def image_target(rels: str) -> str | None:
    m = re.search(r'<Relationship [^>]*Type="[^"]*/image"[^>]*/>', rels)
    return re.search(r'Target="([^"]+)"', m.group(0)).group(1) if m else None


def drawing_path(z_names, read, sheet_path: str) -> tuple[str, str] | None:
    """(the drawing part, its relationships part) of the slip sheet, or None."""
    rels = rels_of(sheet_path)
    if rels not in z_names:
        return None
    m = re.search(r'<Relationship [^>]*Type="[^"]*/drawing"[^>]*/>', read(rels).decode("utf-8"))
    if not m:
        return None
    path = resolve(sheet_path, re.search(r'Target="([^"]+)"', m.group(0)).group(1))
    return path, rels_of(path)


def place_logo(drawing: str, layout: dict, title_row: int, size: tuple[int, int] | None) -> str:
    """The logo's corner (row of the title; column F on the right, B on the left), its size, shown or hidden."""
    col, off = LOGO_LEFT if layout["logo"] == "left" else LOGO_RIGHT
    cx = round(LOGO_EMU * LOGO_SCALE[layout["logo_size"]])
    cy = round(cx * size[1] / size[0]) if size and size[0] else cx
    x = prefix(drawing)
    def frm(m):
        return (f"<{x}from><{x}col>{col}</{x}col><{x}colOff>{off}</{x}colOff><{x}row>{title_row - 1}"
                f"</{x}row><{x}rowOff>25400</{x}rowOff></{x}from>")
    drawing = re.sub(rf"<{x}from>.*?</{x}from>", frm, drawing, count=1, flags=re.S)
    drawing = re.sub(rf'<{x}ext cx="\d+" cy="\d+"\s*/>', f'<{x}ext cx="{cx}" cy="{cy}"/>', drawing, count=1)
    drawing = re.sub(r'<a:ext cx="\d+" cy="\d+"\s*/>', f'<a:ext cx="{cx}" cy="{cy}"/>', drawing, count=1)
    drawing = re.sub(rf'(<{x}cNvPr [^>]*?)\s+hidden="1"', r"\1", drawing, count=1)
    if layout["logo"] == "off":
        drawing = drawing.replace(f"<{x}cNvPr ", f'<{x}cNvPr hidden="1" ', 1)
    return drawing


def prefix(drawing: str) -> str:
    """'xdr:' (Excel's files) or '' (a drawing written with the namespace as default)."""
    return "xdr:" if "<xdr:" in drawing else ""


def logo_corner(drawing: str) -> tuple[int, int, bool] | None:
    """(column, row, hidden) of the drawing's first picture."""
    x = prefix(drawing)
    m = re.search(rf"<{x}from><{x}col>(\d+)</{x}col><{x}colOff>\d+</{x}colOff><{x}row>(\d+)</{x}row>", drawing)
    pr = re.search(rf"<{x}cNvPr [^>]*>", drawing)
    return (int(m.group(1)), int(m.group(2)), 'hidden="1"' in pr.group(0)) if m and pr else None


def print_area(workbook: str, last_row: int) -> str:
    """The slip prints from B2 to its last shown row."""
    return re.sub(r"('CAPYCOURSE SLIP'!\$B\$2:\$F\$)\d+", rf"\g<1>{last_row}", workbook)


def image_size(data: bytes) -> tuple[int, int] | None:
    try:
        from io import BytesIO
        from PIL import Image
        with Image.open(BytesIO(data)) as im:
            return im.size
    except Exception:
        return None
