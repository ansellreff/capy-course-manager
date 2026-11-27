"""Payment proof files. On this PC they are kept in data/uploads/ (private, never uploaded to GitHub); where they live
online is decided at deployment (Vercel Blob free tier, checked then). Only the admin tutor and the student who sent
a proof can open it (capy/pay.py)."""
import os
import secrets

from flask import current_app

MAX_BYTES = 5 * 1024 * 1024
# what a proof may be, recognised by the first bytes of the file (never by its name)
KINDS = {b"\xff\xd8\xff": ("jpg", "image/jpeg"), b"\x89PNG": ("png", "image/png"), b"%PDF": ("pdf", "application/pdf")}


def upload_dir() -> str:
    return current_app.config.get("UPLOAD_DIR") or os.path.join(os.path.dirname(current_app.root_path), "data",
                                                               "uploads")


def kind_of(data: bytes) -> tuple | None:
    for magic, kind in KINDS.items():
        if data.startswith(magic):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("webp", "image/webp")
    return None


def save(data: bytes) -> tuple[str, str]:
    """-> (file name, its type). Raises ValueError for a file that is too big or not a photo / PDF."""
    if len(data) > MAX_BYTES:
        raise ValueError("too_big")
    kind = kind_of(data)
    if not kind:
        raise ValueError("not_allowed")
    name = f"proof_{secrets.token_hex(12)}.{kind[0]}"
    os.makedirs(upload_dir(), exist_ok=True)
    with open(os.path.join(upload_dir(), name), "wb") as f:
        f.write(data)
    return name, kind[1]


def path(name: str) -> str:
    if not name or os.path.basename(name) != name:
        raise ValueError("bad name")
    return os.path.join(upload_dir(), name)
