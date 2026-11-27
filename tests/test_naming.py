"""Guideline chapter 14: every file and folder follows one naming format (fails when a new file breaks it)."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", ".venv", ".tools", "data", "materials", "excel", "__pycache__", ".pytest_cache"}
FIXED = {"README.md", "CLAUDE.md", "CLAUDE-Ansell.md", ".gitignore", ".gitattributes", ".python-version",
         ".vercelignore", "vercel.json", "requirements.txt", "__init__.py", ".env", ".env.example"}   # names a tool needs
DOC = re.compile(r"^[A-Z0-9]+(_[A-Z0-9]+)*\.md$")
LOWER = re.compile(r"^_?[a-z0-9]+(_[a-z0-9]+)*\.[a-z0-9]+$")
FOLDER = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")


def problems() -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        rel = os.path.relpath(dirpath, ROOT).replace("\\", "/")
        for d in dirnames:
            if not FOLDER.match(d):
                out.append(f"folder {rel}/{d}")
        for name in filenames:
            where = f"{rel}/{name}"
            if name in FIXED:
                continue
            if name.endswith(".md"):
                ok = DOC.match(name)
                if rel == "docs/milestones":
                    ok = name == "MILESTONES.md" or re.match(r"^M\d\d_[A-Z0-9_]+\.md$", name)
                elif rel == "docs/studies":
                    ok = re.match(r"^[A-Z0-9_]+_STUDY\.md$", name)
                if not ok:
                    out.append(f"document {where}")
            elif not LOWER.match(name):
                out.append(f"file {where}")
    return out


def test_every_name_follows_the_rule():
    assert problems() == []
