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
