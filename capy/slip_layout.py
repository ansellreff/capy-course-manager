"""The salary slip's layout (owner, 27 Nov 2026: "make the salary slip content adjustable ... edit the placement"):
the slip is made of the blocks of the Excel slip (CAPYCOURSE SLIP), in an order the admin tutor chooses, each shown
or hidden; the top of the slip chooses its parts, the logo's place and size, the brand colour and the title.
The same layout is used by the app's slip, the slip designer and the updated Excel copy (excel_export)."""

# The blocks, top to bottom as in the Excel slip (rows 2-7, 8-10, 11-13, 14-41, 42-44, 45-51, 52)
BLOCKS = ("header", "tutor", "course", "table", "bank", "sign", "footer")
ALWAYS_SHOWN = ("header", "table")                 # the title and the classes are the slip itself
HIDEABLE = tuple(b for b in BLOCKS if b not in ALWAYS_SHOWN)
HEADER_PARTS = ("school", "tagline", "contact", "courses", "number")
LOGO_PLACES = ("right", "left", "off")
LOGO_SIZES = ("s", "m", "l")
LOGO_PX = {"s": 72, "m": 104, "l": 136}            # on screen / paper; the Excel's logo is 104 px (1016000 EMU)

DEFAULTS = {"slip_order": ",".join(BLOCKS), "slip_logo": "right", "slip_logo_size": "m", "slip_color": 0,
            "slip_title_id": "SLIP GAJI TUTOR", "slip_title_en": "TUTOR SALARY SLIP",
            **{f"slip_show_{p}": 1 for p in HEADER_PARTS + HIDEABLE}}
SWITCHES = tuple(f"slip_show_{p}" for p in HEADER_PARTS + HIDEABLE) + ("slip_color",)
NAMES = ("slip_order", "slip_logo", "slip_logo_size", "slip_title_id", "slip_title_en") + SWITCHES


def parse_order(text: str | None) -> list[str] | None:
    """'header,tutor,...' -> the list, only when it holds every block exactly once (else None)."""
    order = [b.strip() for b in (text or "").split(",") if b.strip()]
    return order if sorted(order) == sorted(BLOCKS) else None


def layout(values: dict) -> dict:
    """The settings (as SlipLayout loads them) -> what the slip needs: the blocks in order with shown / hidden, the
    header parts, the logo, the colour, the titles."""
    v = {**DEFAULTS, **{k: x for k, x in values.items() if x is not None}}
    order = parse_order(v["slip_order"]) or list(BLOCKS)
    shown = {b: True if b in ALWAYS_SHOWN else bool(int(v[f"slip_show_{b}"] or 0)) for b in BLOCKS}
    parts = {p: bool(int(v[f"slip_show_{p}"] or 0)) for p in HEADER_PARTS}
    logo = v["slip_logo"] if v["slip_logo"] in LOGO_PLACES else "right"
    size = v["slip_logo_size"] if v["slip_logo_size"] in LOGO_SIZES else "m"
    return {"order": order, "shown": shown, "parts": parts, "logo": logo, "logo_size": size,
            "logo_px": LOGO_PX[size], "color": bool(int(v["slip_color"] or 0)),
            "title": {"id": v["slip_title_id"] or DEFAULTS["slip_title_id"],
                      "en": v["slip_title_en"] or DEFAULTS["slip_title_en"]}}


def load(db) -> dict:
    from .edit import SlipLayout
    return layout(SlipLayout().load(db))
