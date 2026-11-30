"""The WORKFLOW sheet of the updated Excel copy (owner, 28 Nov 2026: "the Workflow sheet only explains the original 4
sheets"): the owner's own rows stay word for word (PENJELASAN SHEET A-E, ALUR KERJA 1-4); after them the app adds the
explanation of the newer sheets (F, G, ...) and the steps with the app (5, 6, ...), in Indonesian like the sheet, in
the same look. The app's rows carry a mark in the hidden column D, so a copy of a copy replaces them instead of adding
them twice. Written inside the file (never re-saved by a library)."""
import html
import math
import re

SHEET = "WORKFLOW_CHANGE NOTE"                    # its name in the updated copy (owner, 28 Nov 2026)
OLD_SHEET = "WORKFLOW"                            # its name in the owner's workbook
MARK = "app"
STEP_HEADER = "ALUR KERJA"
NOTE_HEADER = "CATATAN PERUBAHAN (CHANGE NOTE)"
NOTE_MAX = 400                                    # lines in the sheet; the whole note is in the app (Data → Export log)

SETUP_BLOCKS = (
    "CAPYCOURSE SETUP mendapat blok baru dari aplikasi Capy Course Manager: rekening pembayaran ({AV}:{AZ}), jam "
    "mengajar tutor ({BB}:{BF}), saldo awal setiap rekening dengan tanggalnya ({BH}:{BJ}), dan pengaturan di "
    "{AC}18-{AC}26 (teks slip gaji, aturan pembayaran dan pengingat, jam mengajar sehat per minggu). Yang diketik di "
    "blok ini ikut masuk ke aplikasi saat impor berikutnya.")
FULL_NAMES = (                                    # 0.16: only in a workbook with the Full name column (Setup Q:S)
    "CAPYCOURSE SETUP kolom {Q}, {R}, {S} (Full name, WA Number, LINE ID): nama lengkap, nomor WhatsApp dan LINE ID "
    "setiap murid; semua kolom setelahnya bergeser tiga kolom ke kanan (mis. mata uang di {AA}, pengaturan di {AC}). "
    "Satu nama lengkap = satu murid. Baris les di CAPYCOURSE LESSONS dan RECORDS memakai nama lengkap; bila satu murid "
    "punya dua kursus dengan tutor yang sama, ditulis \"Nama lengkap (nama panggilan)\". Yang diketik di {Q}:{S} ikut "
    "masuk ke aplikasi saat impor berikutnya; sel yang kosong tidak menghapus data di aplikasi.")
SLIP_NUMBER = (                                   # 0.16: only in a workbook with RECORDS' Slip number column
    "CAPYCOURSE RECORDS, tabel SALARY PAYMENTS: kolom {slip} Slip number (otomatis, abu-abu) tepat setelah Paid from "
    "menunjukkan nomor slip setiap pembayaran gaji, sama dengan nomor di CAPYCOURSE SLIP B5 (CC-tahun-bulan-TUTOR). "
    "Jangan diketik. Note ada di {note}, Entered by di {entered}.")
LETTERS = (
    SETUP_BLOCKS.format(AV="AV", AZ="AZ", BB="BB", BF="BF", BH="BH", BJ="BJ", AC="AC"),
    "CAPY FINANCE: ringkasan keuangan dengan istilah keuangan. Bagian 1 SALDO REKENING: untuk setiap rekening saldo "
    "awal + total setoran - total penarikan (gaji dan biaya operasional) = saldo saat ini, total saldo semua rekening, "
    "dan saldo di akhir setiap bulan. Lalu laporan laba rugi per bulan (pendapatan - fee tutor = laba kotor - biaya "
    "operasional = laba bersih), pendapatan per mata pelajaran dan per murid, piutang, biaya operasional per kategori, "
    "dan angka dari aplikasi. Angkanya adalah rumus dari CAPYCOURSE RECORDS dan CAPY EXPENSES.",
    "CAPY EXPENSES: biaya operasional (sewa, internet, bahan ajar, pemasaran, dll.) dengan tanggal, kategori, untuk apa, "
    "jumlah dan rekening yang dipakai. Bisa diketik di aplikasi atau di sheet ini; baris yang diketik di Excel masuk ke "
    "aplikasi saat impor berikutnya.",
    "CAPY LESSON REPORTS: setiap les yang dilaporkan tahun ini (tanggal, tutor, murid, mata pelajaran, kehadiran, sesi, "
    "topik, PR, unit silabus), lalu ringkasan per murid per bulan (laporan bulanan), unit silabus dan kemajuannya per "
    "kursus, serta tugas dan nilainya. Catatan pribadi tutor tetap di aplikasi.",
    "HOW TO START, YEAR, CURRENCY dan BANK ACCOUNT berasal dari file Financial Management dan tidak dipakai oleh "
    "aplikasi. Rumus saldo di BANK ACCOUNT menunjukkan #REF! karena sheet bulanannya tidak ada di file ini; "
    "menghubungkannya dikerjakan nanti di proyek Financial Plan Automation. Saldo rekening CapyCourse ada di CAPY "
    "FINANCE bagian 1.",
    "Salinan latihan (nama file berakhiran _practice.xlsx, ditandai PRACTICE COPY) berisi data latihan (contoh) di "
    "semua sheet untuk mencoba cara kerja Excel. Salinan asli tidak pernah berisi data latihan.",
)
BALANCE_STEP = (
    "Saldo rekening: isi saldo awal setiap rekening dari bank pada suatu tanggal (di aplikasi: Pengaturan > Rekening "
    "pembayaran > Ubah, atau di CAPYCOURSE SETUP {BH}:{BJ}). CAPY FINANCE bagian 1 lalu menghitung saldo saat ini dan "
    "saldo di akhir setiap bulan.")
STEPS = (
    "Aplikasi menulis semuanya ke salinan Excel terbaru: Data > Unduh Excel terbaru (hanya admin tutor), atau "
    "update_excel.bat. File asli tidak pernah diubah, dan setiap salinan diperiksa dulu sebelum diberikan.",
    BALANCE_STEP.format(BH="BH", BJ="BJ"),
    "Biaya operasional dicatat di aplikasi atau di CAPY EXPENSES; CAPY FINANCE menghitung laba bersih dan mengurangi "
    "biaya itu dari saldo rekening yang dipakai.",
    "Setelah setiap les, tutor melaporkan kehadiran, topik, PR dan unit silabus di aplikasi; semuanya muncul di CAPY "
    "LESSON REPORTS dan di laporan bulanan murid.",
    "Salinan yang diubah di Excel bisa diimpor lagi ke aplikasi (Data > Pilih file > Tampilkan pratinjau > Impor "
    "sekarang): yang diketik di kolom ketik (tutor, murid, les, bonus, koreksi, pembayaran gaji, biaya, jam mengajar, "
    "saldo awal) ikut masuk.",
)
CHARS_PER_LINE = 110                      # column C is 111 wide: about this many characters fit on one line


def texts(layout=None, salary_cols: dict | None = None) -> tuple[tuple, tuple]:
    """(the explanations, the steps) for this workbook (0.16): the Setup letters of its own layout (layout: the
    setup_layout.Layout of the workbook; Q:S inserted moves AV to AY …), the full-name explanation when Setup has the
    Full name column, the slip-number explanation when RECORDS has the Slip number column. Without either: LETTERS,
    STEPS."""
    if layout is None and not (salary_cols or {}).get("slip"):
        return LETTERS, STEPS
    c = (lambda x: layout.c(x)) if layout is not None else (lambda x: x)
    letters = [SETUP_BLOCKS.format(**{k: c(k) for k in ("AV", "AZ", "BB", "BF", "BH", "BJ", "AC")})]
    if layout is not None and layout.full_name_mode:
        p = lambda key, default: layout.person_letter(key) or default
        letters.append(FULL_NAMES.format(Q=p("full_name", "Q"), R=p("phone", "R"), S=p("line_id", "S"),
                                         AA=c("AA"), AC=c("AC")))
    if (salary_cols or {}).get("slip"):
        letters.append(SLIP_NUMBER.format(slip=salary_cols["slip"], note=salary_cols["Z"], entered=salary_cols["AE"]))
    letters += list(LETTERS[1:])
    steps = (STEPS[0], BALANCE_STEP.format(BH=c("BH"), BJ=c("BJ")), *STEPS[2:])
    return tuple(letters), steps


def _esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def _rows(xml: str) -> list[tuple[int, str]]:
    data = re.search(r"<sheetData>(.*)</sheetData>|<sheetData/>", xml, re.S)
    body = data.group(1) or "" if data else ""
    return [(int(m.group(1)), m.group(0)) for m in
            re.finditer(r'<row r="(\d+)"[^>]*?(?:/>|>.*?</row>)', body, re.S)]


def _cell(row_xml: str, column: str) -> str | None:
    m = re.search(rf'<c r="{column}\d+"[^>]*?(?:/>|>.*?</c>)', row_xml, re.S)
    return m.group(0) if m else None


def _text(cell: str | None, shared: list[str]) -> str:
    if not cell:
        return ""
    if 't="s"' in cell:
        v = re.search(r"<v>(\d+)</v>", cell)
        if not v or int(v.group(1)) >= len(shared):
            return ""
        si = shared[int(v.group(1))]                      # the <si> body (excel_export.shared_strings): its text
        return html.unescape(re.sub(r"<rPh\b.*?</rPh>|<[^>]+>", "", si, flags=re.S))
    if 't="inlineStr"' in cell:
        return html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>", cell, re.S)))
    v = re.search(r"<v>(.*?)</v>", cell, re.S)
    return html.unescape(v.group(1)) if v else ""


def _style(cell: str | None, default: str = "0") -> str:
    m = re.search(r' s="(\d+)"', cell or "")
    return m.group(1) if m else default


def _move(row_xml: str, old: int, new: int) -> str:
    """The same row at another row number (the row and each of its cells)."""
    row_xml = re.sub(r'^<row r="\d+"', f'<row r="{new}"', row_xml)
    return re.sub(rf'(<c r="[A-Z]+){old}"', rf'\g<1>{new}"', row_xml)


def owner_rows(xml: str, shared: list[str]) -> list[tuple[int, str]]:
    """The owner's own rows: every row without the app's mark in column D."""
    return [(n, x) for n, x in _rows(xml) if _text(_cell(x, "D"), shared) != MARK]


def _line(n: int, label, text: str, s_label: str, s_text: str, s_mark: str) -> str:
    lines = max(1, math.ceil(len(text) / CHARS_PER_LINE))
    label_xml = (f'<c r="B{n}" s="{s_label}"><v>{label}</v></c>' if isinstance(label, int) else
                 f'<c r="B{n}" s="{s_label}" t="inlineStr"><is><t>{_esc(label)}</t></is></c>')
    return (f'<row r="{n}" spans="2:4"{f" ht=\"{13.5 * lines}\" customHeight=\"1\"" if lines > 1 else ""}>'
            f'{label_xml}<c r="C{n}" s="{s_text}" t="inlineStr"><is><t xml:space="preserve">{_esc(text)}</t></is></c>'
            f'<c r="D{n}" s="{s_mark}" t="inlineStr"><is><t>{MARK}</t></is></c></row>')


def build(xml: str, shared: list[str], note: dict | None = None, layout=None,
          salary_cols: dict | None = None) -> tuple[str, int] | None:
    """-> (the new sheet XML, the number of lines the app added), or None when the sheet does not look like the
    owner's (no ALUR KERJA header): then it is left as it is. note: {"title": str, "lines": [str]}: the change note
    since the previous export (0.14), below the steps. layout / salary_cols: see texts() (0.16)."""
    letters_now, steps_now = texts(layout, salary_cols)
    rows = owner_rows(xml, shared)
    head = next((i for i, (_n, x) in enumerate(rows) if _text(_cell(x, "B"), shared).strip().upper() == STEP_HEADER),
                None)
    if head is None:
        return None
    explain, steps = rows[:head], rows[head:]
    last_letter = next((_text(_cell(x, "B"), shared).strip() for _n, x in reversed(explain)
                        if re.fullmatch(r"[A-Z]", _text(_cell(x, "B"), shared).strip())), "@")
    numbers = [int(float(_text(_cell(x, "B"), shared))) for _n, x in steps
               if re.fullmatch(r"\d+(\.0)?", _text(_cell(x, "B"), shared).strip())]
    letter_cell = next((_cell(x, "B") for _n, x in reversed(explain)
                        if re.fullmatch(r"[A-Z]", _text(_cell(x, "B"), shared).strip())), None)
    text_cell = next((_cell(x, "C") for _n, x in reversed(explain) if _cell(x, "C") and 't="s"' in _cell(x, "C")), None)
    step_cell = next((_cell(x, "B") for _n, x in reversed(steps) if _cell(x, "B")), None)
    s_label, s_text, s_step = _style(letter_cell), _style(text_cell), _style(step_cell)
    out = [x for _n, x in explain]
    n = explain[-1][0] if explain else 0
    for i, text in enumerate(letters_now):
        n += 1
        out.append(_line(n, chr(ord(last_letter) + 1 + i), text, s_label, s_text, s_label))
    shift = n + 2 - steps[0][0]                          # ALUR KERJA two rows below the last explanation
    for old, x in steps:
        out.append(_move(x, old, old + max(shift, 0)) if shift > 0 else x)
    n = steps[-1][0] + max(shift, 0)
    for i, text in enumerate(steps_now):
        n += 1
        out.append(_line(n, (max(numbers) if numbers else 0) + 1 + i, text, s_step, s_text, s_label))
    added = len(letters_now) + len(steps_now)
    if note is not None:                                 # 0.14: what changed since the previous export
        head_cell = next((_cell(x, "B") for _n, x in steps if _text(_cell(x, "B"), shared).strip().upper()
                          == STEP_HEADER), None)
        s_head = _style(head_cell)
        n += 2
        out.append(f'<row r="{n}" spans="2:4"><c r="B{n}" s="{s_head}" t="inlineStr"><is><t>{_esc(NOTE_HEADER)}</t>'
                   f'</is></c><c r="D{n}" s="{s_label}" t="inlineStr"><is><t>{MARK}</t></is></c></row>')
        n += 1
        out.append(_line(n, "", note["title"], s_label, s_text, s_label))
        lines = note["lines"][:NOTE_MAX]
        if len(note["lines"]) > NOTE_MAX:
            lines.append(f"... dan {len(note['lines']) - NOTE_MAX} perubahan lagi: lihat aplikasi, Data > Export log.")
        for i, text in enumerate(lines, start=1):
            n += 1
            out.append(_line(n, i, text, s_step, s_text, s_label))
        added += 2 + len(lines)
    new = re.sub(r"<sheetData>.*</sheetData>|<sheetData/>", lambda _m: f"<sheetData>{''.join(out)}</sheetData>",
                 xml, count=1, flags=re.S)
    new = re.sub(r'<dimension ref="[^"]*"/>', f'<dimension ref="B3:D{n}"/>', new, count=1)
    hidden = '<col min="4" max="4" width="6" hidden="1" customWidth="1"/>'
    if 'min="4" max="4"' not in new:                     # the app's mark column stays hidden
        new = new.replace("</cols>", hidden + "</cols>", 1) if "</cols>" in new else \
            new.replace("<sheetData>", f"<cols>{hidden}</cols><sheetData>", 1)
    return new, added


def check(exp_xml: str, exp_shared: list[str], src_xml: str, src_shared: list[str], with_note: bool = True,
          layout=None, salary_cols: dict | None = None) -> list[str]:
    """The owner's rows all still there, in the same order and words; every app line exactly once (with this
    workbook's letters, 0.16); the change note header once (0.14)."""
    letters_now, steps_now = texts(layout, salary_cols)
    mine = lambda xml, shared: [(_text(_cell(x, "B"), shared), _text(_cell(x, "C"), shared))
                                for _n, x in owner_rows(xml, shared)]
    problems = []
    if mine(exp_xml, exp_shared) != mine(src_xml, src_shared):
        problems.append(f"{SHEET}: the owner's own rows changed")
    lines_now = [_text(_cell(x, "C"), exp_shared) for _n, x in _rows(exp_xml)]
    missing = [t for t in letters_now + steps_now if lines_now.count(t) != 1]
    if missing:
        problems.append(f"{SHEET}: {len(missing)} of the app's lines are missing or twice")
    heads = sum(1 for _n, x in _rows(exp_xml) if _text(_cell(x, "B"), exp_shared) == NOTE_HEADER)
    if with_note and heads != 1:
        problems.append(f"{SHEET}: the change note is missing or twice")
    if 'min="4" max="4"' not in exp_xml or 'hidden="1"' not in exp_xml:
        problems.append(f"{SHEET}: the app's mark column D is not hidden")
    return problems
