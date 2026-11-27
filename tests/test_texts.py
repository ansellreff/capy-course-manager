"""Every text a page or the code asks for exists in both languages (a missing one would show as a raw key)."""
import glob
import os
import re

from capy.i18n import texts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# a complete key: t("a.b") followed by ")" or "," (not a key built from pieces, like t("status." ~ x))
LITERAL = re.compile(r"""\b(?:t|st)\(\s*['"]([a-z_]+(?:\.[a-zA-Z0-9_+]+)+)['"]\s*[,)]""")   # st(): the slip


def used_keys() -> set[str]:
    keys = set()
    for path in glob.glob(os.path.join(ROOT, "capy", "**", "*.*"), recursive=True):
        if path.endswith((".html", ".py")):
            with open(path, encoding="utf-8") as f:
                keys |= set(LITERAL.findall(f.read()))
    return keys


def test_every_text_used_exists_in_both_languages():
    en, idn = texts("en"), texts("id")
    missing = sorted(k for k in used_keys() if k not in en or k not in idn)
    assert missing == []


def test_every_kind_of_record_has_its_titles_and_fields(app):
    """Keys built from pieces (form titles, the change log's names, field labels) for every kind of record."""
    from capy.edit import ENTITIES, ONE_RECORD
    en, idn = texts("en"), texts("id")
    want = set()
    with app.app_context():
        from capy.db import get_db
        db = get_db()
        for key, ent in ENTITIES.items():
            want.add(f"entity.{key}")
            if key not in ONE_RECORD and key not in ("report", "lesson_pay"):
                want |= {f"form.title_new.{key}", f"form.title_edit.{key}"}
            want |= {f"field.{f.name}" for f in ent.fields(db)}
    assert sorted(k for k in want if k not in en or k not in idn) == []
