"""Version 0.15 (owner, 29 Nov 2026): three columns inserted after Setup P (Full name, WA Number, LINE ID); the app
finds Setup's columns by the header row, keeps the student's full name / WhatsApp / LINE ID (two-way), counts one full
name as one student (split / join), and writes lesson rows with the full name ("Full name (nickname)" when that full
name has two courses with the same teacher). MADE-UP data only."""
import os
import re
from io import BytesIO

from openpyxl import load_workbook

from capy.db import get_db
from capy.excel_export import export, verify
from capy.setup_layout import from_cells
from conftest import post
from test_app import add
from test_excel_export import LESSONS, SETUP, workbook
from test_tutor_pay import import_bytes


def new_layout(rows: list[tuple] | None = None, names: bool = True) -> bytes:
    """The made-up test workbook with three columns inserted after P, like the owner did. rows: extra student rows
    (nickname, full name, WA, LINE, teacher, class type, price); names=False leaves Ayu's and Bayu's Q:S empty."""
    wb = load_workbook(BytesIO(workbook()))
    ws = wb[SETUP]
    ws.insert_cols(17, 3)                                  # openpyxl moves the cells (not formulas or dropdowns)
    ws["Q5"], ws["R5"], ws["S5"], ws["T5"] = "Full name", "WA Number", "LINE ID ", "Teacher (the tag)"
    ws["AA6"] = "=V6-W6"                                    # the teacher's fee formula, moved like Excel does
    for dv in ws.data_validations.dataValidation:          # the dropdowns, moved like Excel does
        dv.sqref = " ".join(
            ":".join(re.sub(r"^([A-Z]+)", lambda m: shift(m.group(1)), part) for part in rng.split(":"))
            for rng in str(dv.sqref).split())
    if names:
        ws["Q6"], ws["R6"] = "Ayu Lestari", "0812 1111 2222"   # Ayu (Tina)
        ws["Q7"], ws["S7"] = "Bayu Pratama", "bayu.p"          # Bayu (Rudi)
    for i, (nick, full, wa, line, teacher, ct, price) in enumerate(rows or [], start=8):
        ws[f"P{i}"], ws[f"Q{i}"], ws[f"R{i}"], ws[f"S{i}"] = nick, full, wa, line
        ws[f"T{i}"], ws[f"U{i}"], ws[f"V{i}"], ws[f"X{i}"] = teacher, ct, price, "Yes"
    out = BytesIO()
    wb.save(out)                                           # a made-up test workbook only
    return out.getvalue()


def shift(letters: str) -> str:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    if n > 16:
        n += 3
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def people(app):
    with app.app_context():
        return get_db().all("SELECT u.id, u.name, u.full_name, u.phone, u.line_id, u.active, u.note, s.nickname, "
                            "tu.name AS tutor FROM students s JOIN users u ON u.id = s.user_id "
                            "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id "
                            "ORDER BY s.id")


def source_of(app):
    src = os.path.join(app.config["EXCEL_DIR"], "source")
    return os.path.join(src, sorted(os.listdir(src))[-1])


def test_the_layout_follows_the_header_row():
    old = from_cells([None] * 15 + ["Student", "Teacher (the tag)"])
    new = from_cells([None] * 15 + ["Student", "Full name", "WA Number", "LINE ID ", "Teacher (the tag)"])
    assert old.offset == 0 and not old.full_name_mode and old.ref("AC7") == "AC7"
    assert new.offset == 3 and new.full_name_mode and new.ref("AC7") == "AF7" and new.ref("A6") == "A6"
    assert new.person == {"full_name": 17, "phone": 18, "line_id": 19}
    assert new.formula("='CAPYCOURSE SETUP'!$AZ$6:$AZ$25") == "='CAPYCOURSE SETUP'!$BC$6:$BC$25"


def test_full_name_whatsapp_and_line_come_in_and_go_out(admin, app, tmp_path):
    import_bytes(admin, new_layout())
    rows = {r["nickname"]: r for r in people(app)}
    assert rows["Ayu"]["full_name"] == "Ayu Lestari" and rows["Ayu"]["phone"] == "0812 1111 2222"
    assert rows["Bayu"]["full_name"] == "Bayu Pratama" and rows["Bayu"]["line_id"] == "bayu.p"
    page = admin.get(f"/students/{rows['Bayu']['id']}").data.decode()
    assert "Bayu Pratama" in page and "bayu.p" in page and "LINE ID" in page and "WhatsApp number" in page
    add(admin, "student", {"name": "Ayu", "full_name": "Ayu Lestari", "level": "", "phone": "0812 1111 2222",
                           "line_id": "ayu.l", "email": "", "address": "", "birth_date": "", "note": ""},
        row_id=rows["Ayu"]["id"])                                    # LINE ID typed in the app
    with app.app_context():
        db = get_db()
        cid = db.value("SELECT s.id FROM students s JOIN users u ON u.id = s.user_id WHERE u.name = 'Ayu'")
    add(admin, "slot", {"student_id": str(cid), "weekday": "0", "start_time": "16:00", "minutes": "60", "tz": "+7",
                        "active": "1"})
    with app.app_context():
        lid = get_db().value("SELECT id FROM lessons WHERE student_id = ? ORDER BY start_utc LIMIT 1", cid)
    add(admin, "report", {"attendance": "present", "sessions": "1", "topic": "x"}, row_id=lid)
    with app.app_context():
        db = get_db()
        first, second = str(tmp_path / "first.xlsx"), str(tmp_path / "second.xlsx")
        report = export(db, source_of(app), first)
        assert verify(db, first, source_of(app)) == []
        export(db, first, second)                                    # a copy of a copy
        assert verify(db, second, first) == []
    wb = load_workbook(first)
    ws = wb[SETUP]
    row = next(r for r in range(6, 20) if ws[f"P{r}"].value == "Ayu")
    assert ws[f"Q{row}"].value == "Ayu Lestari" and ws[f"S{row}"].value == "ayu.l"     # Setup Q:S from the app
    assert ws[f"T{row}"].value == "Tina" and ws["AF11"].value is not None             # the rest moved, still right
    ls = wb[LESSONS]
    assert "Ayu Lestari" in [ls.cell(r, 3).value for r in range(6, 20)]               # the lesson by full name
    assert report["lesson_names"] >= 1 and "Ayu" not in [ls.cell(r, 3).value for r in range(6, 20)]


def test_one_full_name_is_one_student_split_and_join(admin, app):
    # first without full names: the two "Ayu" rows are one student (same nickname), "Bay" is a student of its own
    first = [("Ayu", "", "", "", "Rudi", "Private", 50000), ("Bay", "", "", "", "Tina", "Private", 50000)]
    import_bytes(admin, new_layout(first, names=False))
    assert len({r["id"] for r in people(app) if r["nickname"] == "Ayu"}) == 1
    # then the full names: the second "Ayu" is another child (split); "Bay" is the same child as Bayu (join)
    rows = [("Ayu", "Ayu Wulandari", "", "", "Rudi", "Private", 50000),
            ("Bay", "Bayu Pratama", "", "", "Tina", "Private", 50000)]
    page = post(admin, "/data/import", {"workbook": (BytesIO(new_layout(rows)), "copy.xlsx")},
                content_type="multipart/form-data").data.decode()
    assert "Students: one full name = one student" in page and "Joined" in page and "Split" in page
    payload = re.search(r'name="payload" value="([^"]+)"', page).group(1)
    post(admin, "/data/import/save", {"payload": payload})
    rows_now = people(app)
    ayus = {r["full_name"]: r["id"] for r in rows_now if r["nickname"] == "Ayu"}
    assert set(ayus) == {"Ayu Lestari", "Ayu Wulandari"} and len(set(ayus.values())) == 2     # split: two children
    bayu = {r["id"] for r in rows_now if r["full_name"] == "Bayu Pratama"}
    assert len(bayu) == 1                                                                    # joined: one child
    assert len([r for r in rows_now if r["full_name"] == "Bayu Pratama"]) == 2               # with both courses
    with app.app_context():
        left = get_db().one("SELECT active, note FROM users WHERE role = 'student' AND name = 'Bay'")
    assert left["active"] == 0 and "[joined into student #" in left["note"]                 # kept, never deleted
    assert ">Bay</a>" not in admin.get("/students").data.decode()                           # not listed any more


def test_the_same_full_name_twice_with_one_teacher_is_written_with_the_nickname(admin, app, tmp_path):
    rows = [("Ayu G", "Ayu Lestari", "", "", "Tina", "Group", 40000)]       # Ayu's second course with Tina
    import_bytes(admin, new_layout(rows))
    from capy.student_names import all_written
    with app.app_context():
        written = sorted(all_written(get_db()).values())
    assert "Ayu Lestari (Ayu)" in written and "Ayu Lestari (Ayu G)" in written and "Bayu Pratama" in written
    with app.app_context():
        db = get_db()
        first = str(tmp_path / "first.xlsx")
        export(db, source_of(app), first)
        assert verify(db, first, source_of(app)) == []


def test_a_correction_typed_in_the_app_is_named_like_the_lessons(admin, app):
    """0.16: on the tutor's month page a correction of a student course carries the full name, like its lessons
    (before: the nickname, so "Per student" showed the child twice)."""
    import_bytes(admin, new_layout())
    with app.app_context():
        db = get_db()
        cid, tid = db.one("SELECT s.id, s.tutor_id FROM students s WHERE s.nickname = 'Ayu'").values()
    add(admin, "correction", {"tutor_id": str(tid), "day": "2026-10-20", "student_id": str(cid), "sessions": "-1",
                              "note": "made-up correction"})
    from capy.tutor_pay import Rules, items
    with app.app_context():
        db = get_db()
        rows = items(db, Rules.from_db(db, 500.0), "2026-10", tid)[tid]
    mine = [r for r in rows if r["kind"] == "Correction"]
    assert mine and mine[0]["student"] == "Ayu Lestari"


# ---------------------------------------------------------------- 0.17: the three cases of the owner's file (2 Dec 2026)

def edited(data: bytes, cells: dict) -> bytes:
    """A made-up workbook with some cells changed ({"SHEET!A1": value})."""
    wb = load_workbook(BytesIO(data))
    for ref, value in cells.items():
        sheet, cell = ref.split("!")
        wb[sheet][cell] = value
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def test_rows_repeating_each_other_are_one_course_without_a_bracket(admin, app, tmp_path):
    """QC: Setup repeats a row (same nickname, full name and tutor): one course, written "Ayu Lestari", and a lesson
    typed "Ayu Lestari (Ayu)" (the old bracket) becomes "Ayu Lestari" in the copy."""
    data = edited(new_layout([("Ayu", "Ayu Lestari", "", "", "Tina", "Private", 60000)]),
                  {f"{LESSONS}!B7": 46310, f"{LESSONS}!C7": "Ayu Lestari (Ayu)", f"{LESSONS}!D7": "Lesson"})
    import_bytes(admin, data)
    from capy.student_names import all_written
    with app.app_context():
        db = get_db()
        assert db.value("SELECT COUNT(*) FROM students WHERE nickname = 'Ayu'") == 1
        assert "Ayu Lestari" in all_written(db).values()
        assert not any("(" in w for w in all_written(db).values())
        assert db.value("SELECT COUNT(*) FROM pay_records WHERE source = 'excel' AND excel_row = 7") == 1
        first = str(tmp_path / "first.xlsx")
        export(db, source_of(app), first)
        assert verify(db, first, source_of(app)) == []
    assert load_workbook(first)[LESSONS]["C7"].value == "Ayu Lestari"


def test_the_bracket_formula_is_upgraded_once():
    from capy.excel_export import upgrade_written
    q, t, p = ("'CAPYCOURSE SETUP'!$Q$6:$Q$505", "'CAPYCOURSE SETUP'!$T$6:$T$505", "'CAPYCOURSE SETUP'!$P$6:$P$505")
    old = f'IF({q}="",{p},IF(COUNTIFS({q},{q},{t},{t})&gt;1,{q}&amp;" ("&amp;{p}&amp;")",{q}))'
    new, n = upgrade_written(old)
    assert n == 1 and f'COUNTIFS({q},{q},{t},{t},{p},"&lt;&gt;"&amp;{p})&gt;0' in new
    assert upgrade_written(new) == (new, 0)


def test_two_children_with_the_same_nickname_at_the_same_tutor(admin, app, tmp_path):
    """QB: a second Setup row with the same nickname and tutor but another full name is another child: a course of
    its own; the first child keeps their course and lessons."""
    import_bytes(admin, new_layout())
    with app.app_context():
        first_course = get_db().value("SELECT id FROM students WHERE nickname = 'Ayu'")
    page = import_bytes(admin, new_layout([("Ayu", "Ayu Wulandari", "", "", "Tina", "Group", 40000)])).data.decode()
    assert "Ayu · Ayu Wulandari (Tina)" in page
    with app.app_context():
        db = get_db()
        rows = db.all("SELECT s.id, s.class_type, u.full_name FROM students s JOIN users u ON u.id = s.user_id "
                      "WHERE s.nickname = 'Ayu' ORDER BY s.id")
        assert [(r["id"] == first_course, r["full_name"]) for r in rows] == [(True, "Ayu Lestari"),
                                                                            (False, "Ayu Wulandari")]
        assert rows[1]["class_type"] == "Group"
        out = str(tmp_path / "copy.xlsx")
        export(db, source_of(app), out)
        assert verify(db, out, source_of(app)) == []
    ws = load_workbook(out)[SETUP]
    assert {ws[f"Q{r}"].value: ws[f"U{r}"].value for r in (6, 8)} == {"Ayu Lestari": "Private", "Ayu Wulandari": "Group"}


def test_lessons_follow_a_corrected_full_name(admin, app, tmp_path):
    """QA: Ayu's row with Rudi gets another child's full name: Rudi's lessons written with the old name are renamed,
    in the app at once and in the Excel by the next copy."""
    base = [("Ayu", "Ayu Lestari", "", "", "Rudi", "Private", 50000)]
    lesson = {f"{LESSONS}!P7": 46310, f"{LESSONS}!Q7": "Ayu Lestari", f"{LESSONS}!R7": "Lesson"}
    import_bytes(admin, edited(new_layout(base), lesson))
    changed = edited(new_layout([("Ayu", "Ayu Wulandari", "", "", "Rudi", "Private", 50000)]), lesson)
    page = import_bytes(admin, changed).data.decode()
    assert "Lesson rows renamed" in page and "Ayu Wulandari (1 lesson rows)" in page
    with app.app_context():
        db = get_db()
        rudi = db.value("SELECT t.id FROM tutors t JOIN users u ON u.id = t.user_id WHERE u.name = 'Rudi'")
        assert db.value("SELECT student_name FROM pay_records WHERE tutor_id = ? AND excel_row = 7", rudi) == \
            "Ayu Wulandari"
        assert db.value("SELECT u.full_name FROM students s JOIN users u ON u.id = s.user_id "
                        "WHERE s.tutor_id = ? AND s.nickname = 'Ayu'", rudi) == "Ayu Wulandari"
        assert db.value("SELECT COUNT(*) FROM name_aliases WHERE old_name = 'Ayu Lestari'") == 1
        out = str(tmp_path / "copy.xlsx")
        export(db, source_of(app), out)
        assert verify(db, out, source_of(app)) == []
    ls = load_workbook(out)[LESSONS]
    assert ls["Q7"].value == "Ayu Wulandari" and ls["C6"].value == "Ayu Lestari"     # Tina's lesson keeps its name
    import_bytes(admin, changed)                       # the same file again, still the old name: no step back
    with app.app_context():
        assert get_db().value("SELECT student_name FROM pay_records WHERE tutor_id = ? AND excel_row = 7", rudi) == \
            "Ayu Wulandari"
