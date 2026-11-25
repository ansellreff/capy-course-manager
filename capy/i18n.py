"""Two languages, one key list: capy/i18n/en.json is the master, id.json the Indonesian text for the same keys
(a test checks both have exactly the same keys)."""
import json
import os

from flask import g

LANGS = {"en": "English", "id": "Bahasa Indonesia"}
_HERE = os.path.join(os.path.dirname(__file__), "i18n")
_cache: dict[str, dict] = {}


def texts(lang: str) -> dict:
    if lang not in _cache:
        with open(os.path.join(_HERE, f"{lang}.json"), encoding="utf-8") as f:
            _cache[lang] = json.load(f)
    return _cache[lang]


def t(key: str, **values) -> str:
    lang = getattr(g, "lang", "en")
    text = texts(lang).get(key) or texts("en").get(key) or key
    return text.format(**values) if values else text
