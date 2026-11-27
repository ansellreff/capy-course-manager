"""The brand (owner, 27 Nov 2026: "a setting feature where the user can adjust the webapp brand logo and identity"):
logo, school name, app name, tagline, contact line and main colour (Settings → Brand). The salary slip chooses which
of them it shows (slip designer, `slip_layout`).

The logo is checked (a real JPG / PNG / WEBP picture), turned the right way up, stripped of its hidden photo data
(e.g. where a photo was taken), shrunk to at most 512 px and kept in the database (works the same online). Old logos
stay, so a change can be undone."""
import base64
import hashlib
from io import BytesIO

from .db import now_utc

MAX_UPLOAD = 5 * 1024 * 1024           # what the browser may send; it shrinks the picture first
MAX_SIDE = 512

# Main colours to choose from, each checked for contrast in light and dark mode (text on the page, text on a
# coloured button, text on the light tint). light / dark: (primary, primary-soft, text on primary);
# excel: (title colour, table header fill) of the Excel slip when "brand colour on the slip" is on.
COLORS = {
    "blue": {"light": ("#2f55c8", "#e4ebfb", "#f7f9ff"), "dark": ("#7b9bff", "#233056", "#10162a"),
             "excel": ("2F55C8", "E4EBFB")},
    "teal": {"light": ("#0f6b64", "#dcf0ed", "#f4fbfa"), "dark": ("#4fd1c5", "#133a37", "#06201d"),
             "excel": ("0F6B64", "DCF0ED")},
    "green": {"light": ("#2b6a30", "#e2efe3", "#f5fbf5"), "dark": ("#7fd48b", "#1d3a22", "#0b1f0e"),
              "excel": ("2B6A30", "E2EFE3")},
    "purple": {"light": ("#6a3cbc", "#ece4fa", "#faf7ff"), "dark": ("#b99eff", "#2f2550", "#160d2b"),
               "excel": ("6A3CBC", "ECE4FA")},
    "orange": {"light": ("#954815", "#f6e6da", "#fffaf6"), "dark": ("#f0a46a", "#3d2717", "#241307"),
               "excel": ("954815", "F6E6DA")},
    "rose": {"light": ("#a8204a", "#f8e1e8", "#fff7f9"), "dark": ("#ff8fb0", "#44202c", "#2a0a14"),
             "excel": ("A8204A", "F8E1E8")},
}
DEFAULT_COLOR = "blue"


def process_logo(data: bytes) -> tuple[bytes, str, int, int]:
    """A picture someone uploaded -> (bytes, mime, width, height) to keep. Raises ValueError(text key)."""
    from PIL import Image, ImageOps
    if not data:
        raise ValueError("brand.logo_none")
    if len(data) > MAX_UPLOAD:
        raise ValueError("brand.logo_too_big")
    Image.MAX_IMAGE_PIXELS = 40_000_000            # a "picture bomb" (huge when opened) is refused
    try:
        with Image.open(BytesIO(data)) as probe:
            kind = probe.format
            probe.verify()
        im = Image.open(BytesIO(data))
        im.load()
    except Exception:                               # not a picture, damaged, or far too big
        raise ValueError("brand.logo_not_picture")
    if kind not in ("PNG", "JPEG", "WEBP"):
        raise ValueError("brand.logo_type")
    im = ImageOps.exif_transpose(im)
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    out = BytesIO()
    if alpha:                                       # see-through parts stay see-through
        im.convert("RGBA").save(out, "PNG", optimize=True)
        mime = "image/png"
    else:
        im.convert("RGB").save(out, "JPEG", quality=90, optimize=True)
        mime = "image/jpeg"
    return out.getvalue(), mime, im.width, im.height


def add_logo(db, data: bytes, who: str, source: str = "app") -> int:
    """Keep a (processed) logo; returns its id. The same picture twice is kept once."""
    raw, mime, w, h = process_logo(data)
    sha = hashlib.sha256(raw).hexdigest()
    same = db.value("SELECT id FROM images WHERE kind = 'logo' AND sha = ?", sha)
    if same:
        return same
    return db.insert("images", {"kind": "logo", "mime": mime, "data": base64.b64encode(raw).decode("ascii"),
                                "width": w, "height": h, "sha": sha, "source": source, "created_at": now_utc(),
                                "created_by": who})


def logo_id(db) -> int | None:
    v = db.setting("logo_id")
    return int(v) if v and str(v).isdigit() and db.value("SELECT id FROM images WHERE id = ?", int(v)) else None


def logo_info(db) -> dict | None:
    lid = logo_id(db)
    return db.one("SELECT id, mime, width, height, sha, source FROM images WHERE id = ?", lid) if lid else None


def logo_bytes(db, image_id: int) -> tuple[bytes, str] | None:
    r = db.one("SELECT data, mime FROM images WHERE id = ? AND kind = 'logo'", image_id)
    return (base64.b64decode(r["data"]), r["mime"]) if r else None


def set_logo(db, user: dict, new_id: int | None) -> int:
    """Use another logo (or none); logged so it can be undone. Returns the change log id."""
    old = logo_id(db)
    db.set_setting("logo_id", new_id or "")
    log_id = db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "logo",
                                      "row_id": new_id or 0, "action": "update" if new_id else "remove",
                                      "before": str(old or ""), "after": str(new_id or "")})
    db.commit()
    return log_id


def brand(db) -> dict:
    """What every page needs: names, colour and the logo (without its bytes)."""
    from .edit import Brand
    b = Brand().load(db)
    color = b.get("brand_color") if b.get("brand_color") in COLORS else DEFAULT_COLOR
    return {**b, "brand_color": color, "logo": logo_info(db)}
