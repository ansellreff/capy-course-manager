"""Getting ready for real use (milestone 5): the health page, the daily self-check, the phone's home screen
(name, icon, an offline page) and the invitation message for tutors and students. All free; nothing here holds
personal data except the invitation, which only the admin tutor sees."""
import json
import os
import re
from io import BytesIO
from urllib.parse import quote

from flask import Blueprint, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for

from . import VERSION, schedule
from .auth import login_required
from .db import get_db
from .i18n import LANGS, t_in

bp = Blueprint("live", __name__)
_icons: dict = {}


# ---------------------------------------------------------------- health and the daily self-check

@bp.get("/health")
def health():
    """For a host or a watcher: does the app run and reach its database? (no personal data)"""
    try:
        get_db().value("SELECT 1")
        ok = True
    except Exception:
        ok = False
    return jsonify({"ok": ok, "version": VERSION, "database": ok}), (200 if ok else 503)


@bp.get("/cron/self-check")
def cron_self_check():
    """Called once a day by Vercel's timer (vercel.json, made again on the day the app goes online:
    docs/ONLINE_STORAGE_EXPLAINED.md part 5). Vercel sends 'Authorization: Bearer <CRON_SECRET>'."""
    secret = os.environ.get("CRON_SECRET", "")
    if not secret or request.headers.get("Authorization", "") != f"Bearer {secret}":
        abort(403)
    from .selfcheck import check_and_tell
    result = check_and_tell(get_db(), schedule.today_in("+7"))
    return jsonify({"ok": result["ok"], "problems": len(result["problems"])})


@bp.post("/settings/self-check")
@login_required("admin")
def self_check_now():
    from .selfcheck import check_and_tell
    result = check_and_tell(get_db(), schedule.today_in(g.tz), force=True)
    flash(t_in(g.lang, "selfcheck.ok_now") if result["ok"]
          else t_in(g.lang, "selfcheck.problems_now", n=len(result["problems"])), "success" if result["ok"] else "error")
    return redirect(url_for("main.settings", _anchor="selfcheck"))


# ---------------------------------------------------------------- the phone's home screen

def _icon_png(size: int, maskable: bool = False) -> bytes:
    """The brand logo (or the first letter of the app's name) as a square icon; 'maskable' keeps a safe margin."""
    from PIL import Image, ImageDraw, ImageFont
    from .brand import COLORS, brand, logo_bytes
    b = brand(get_db())
    key = (b["logo"]["id"] if b["logo"] else None, b["brand_color"], b["app_name"], size, maskable)
    if key in _icons:
        return _icons[key]
    canvas = Image.new("RGBA", (size, size), (251, 252, 253, 255))
    inner = int(size * (0.72 if maskable else 0.9))
    if b["logo"]:
        raw, _mime = logo_bytes(get_db(), b["logo"]["id"])
        logo = Image.open(BytesIO(raw)).convert("RGBA")
        logo.thumbnail((inner, inner))
        canvas.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2))
    else:
        color = COLORS[b["brand_color"]]["light"][0]
        draw = ImageDraw.Draw(canvas)
        m = (size - inner) // 2
        draw.rounded_rectangle((m, m, size - m, size - m), radius=inner // 4, fill=color)
        font = ImageFont.load_default(size=int(inner * 0.6))
        letter = (b["app_name"] or "C")[:1].upper()
        draw.text((size / 2, size / 2), letter, fill=(247, 249, 255), font=font, anchor="mm")
    out = BytesIO()
    canvas.save(out, "PNG", optimize=True)
    _icons[key] = out.getvalue()
    return _icons[key]


@bp.get("/brand/icon-<int:size>.png")
def icon(size):
    if size not in (180, 192, 512):
        abort(404)
    resp = Response(_icon_png(size, maskable=request.args.get("m") == "1"), mimetype="image/png")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@bp.get("/manifest.webmanifest")
def manifest():
    """Lets a phone add the app to its home screen (name, icon, colours, opens without the browser bar)."""
    from .brand import COLORS, brand
    b = brand(get_db())
    v = b["logo"]["id"] if b["logo"] else 0
    data = {"name": b["app_name"], "short_name": b["app_name"][:12], "start_url": "/", "scope": "/",
            "display": "standalone", "background_color": "#f3f5f8",
            "theme_color": COLORS[b["brand_color"]]["light"][0],
            "icons": [{"src": f"/brand/icon-192.png?v={v}", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                      {"src": f"/brand/icon-512.png?v={v}", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                      {"src": f"/brand/icon-512.png?m=1&v={v}", "sizes": "512x512", "type": "image/png",
                       "purpose": "maskable"}]}
    return Response(json.dumps(data), mimetype="application/manifest+json")


@bp.get("/sw.js")
def service_worker():
    """Only one job: without internet, show a friendly 'You are offline' page. Nothing private is kept on the
    phone (no page is stored except that one)."""
    css = url_for("static", filename="app.css") + f"?v={VERSION}"
    js = f"""const CACHE = "capy-offline-{VERSION}";
const KEEP = ["/offline", "{css}"];
self.addEventListener("install", (e) => {{ e.waitUntil(caches.open(CACHE).then((c) => c.addAll(KEEP))); self.skipWaiting(); }});
self.addEventListener("activate", (e) => {{ e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())); }});
self.addEventListener("fetch", (e) => {{
  if (e.request.mode !== "navigate") return;
  e.respondWith(fetch(e.request).catch(() => caches.match("/offline")));
}});
"""
    resp = Response(js, mimetype="text/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    resp.headers["Service-Worker-Allowed"] = "/"
    return resp


@bp.get("/offline")
def offline():
    return render_template("offline.html")


# ---------------------------------------------------------------- inviting tutors and students

def wa_number(phone: str | None) -> str | None:
    """'0812-3456 7890' -> '6281234567890' (WhatsApp wants the country code, digits only); None when unclear."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("0"):
        digits = "62" + digits[1:]                          # an Indonesian number written the local way
    return digits if 9 <= len(digits) <= 15 else None


def invite_text(person: dict, lang: str, school: str, app_url: str | None) -> str:
    role = "tutor" if person["role"] == "tutor" else "student"
    address = app_url or t_in(lang, "invite.no_address_yet")
    return t_in(lang, f"invite.message_{role}", name=person["name"], school=school, url=address, code=person["code"])


@bp.get("/invite/<int:user_id>")
@login_required("admin")
def invite(user_id):
    """A ready message (in the person's language, or the one chosen) to paste into WhatsApp: the app's address,
    their sign-in code, how to choose a password and install it. Free: no message service."""
    from .brand import brand
    db = get_db()
    person = db.one("SELECT id, name, role, code, phone, lang, password_hash FROM users WHERE id = ? "
                    "AND role IN ('tutor', 'student')", user_id)
    if not person:
        abort(404)
    lang = request.args.get("lang") or person["lang"] or "id"
    if lang not in LANGS:
        lang = "id"
    b = brand(db)
    url = b.get("app_url") or None
    local = not url or "127.0.0.1" in url or "localhost" in url
    text = invite_text(person, lang, b["school_name"], url)
    number = wa_number(person["phone"])
    wa = f"https://wa.me/{number}?text={quote(text)}" if number else f"https://wa.me/?text={quote(text)}"
    back = url_for("main.tutor", row_id=db.value("SELECT id FROM tutors WHERE user_id = ?", user_id)) \
        if person["role"] == "tutor" else url_for("main.student", row_id=user_id)
    return render_template("invite.html", person=person, lang=lang, text=text, wa=wa, number=number, local=local,
                           back=back, signed_up=bool(person["password_hash"]))
