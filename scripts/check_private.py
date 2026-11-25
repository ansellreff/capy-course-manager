r"""Blocks a commit or upload that contains private details or a secret (guideline chapter 9).

Checks every file git would commit (tracked + new, not ignored) for:
- the words in .tools\private-words.txt (the owner's Windows user name, e-mail ...; that file itself is never
  committed, so this script holds no private details);
- secret-looking text (database passwords in URLs, GitHub / Vercel tokens, private keys).
Exit code 1 = something found (the file and line are named, the secret itself is never printed)."""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = os.path.join(ROOT, ".tools", "git", "cmd", "git.exe")
SECRETS = [re.compile(p) for p in (
    r"postgres(?:ql)?://[^:\s/]+:[^@\s]+@",            # a database URL with its password
    r"\bnpg_[A-Za-z0-9]{8,}", r"\bghp_[A-Za-z0-9]{20,}", r"\bgithub_pat_[A-Za-z0-9_]{20,}",
    r"\bvercel_blob_rw_[A-Za-z0-9_]{10,}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----")]


def files() -> list[str]:
    out = subprocess.run([GIT, "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def private_words() -> list[str]:
    path = os.path.join(ROOT, ".tools", "private-words.txt")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [w.strip().lower() for w in f if w.strip() and not w.startswith("#")]


def main() -> int:
    words = private_words()
    found = 0
    for name in files():
        path = os.path.join(ROOT, name)
        if not os.path.isfile(path) or os.path.getsize(path) > 5_000_000:
            continue
        try:
            with open(path, encoding="utf-8") as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            continue                                     # pictures and other binary files
        for n, line in enumerate(lines, 1):
            low = line.lower()
            if any(w in low for w in words):
                print(f"PRIVATE DETAIL in {name}, line {n}")
                found += 1
            if any(p.search(line) for p in SECRETS):
                print(f"SECRET-LOOKING TEXT in {name}, line {n}")
                found += 1
    if found:
        print(f"Stopped: {found} problem(s). Remove them before committing.")
        return 1
    print(f"Privacy check OK ({len(files())} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
