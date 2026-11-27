"""Money: the CapyCourse rules (docs/studies/CAPYCOURSE_EXCEL_STUDY.md, "The rules behind the automatic columns"), the
IDR / NTD exchange rate, and how amounts are shown. Amounts are whole numbers (rupiah, NT dollars): exact, no
rounding errors. Computed amounts are in rupiah, like the Excel file."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

from .db import now_utc

CURRENCIES = ("IDR", "NTD")
SYMBOL = {"IDR": "Rp", "NTD": "NT$"}
DEFAULT_ADMIN_FEE = 5000
RATE_URL = "https://open.er-api.com/v6/latest/TWD"      # free, no key, daily; credit link shown in the app
RATE_SOURCE = "ExchangeRate-API (open.er-api.com)"
FALLBACK_IDR_PER_NTD = 500.0                             # only until the first rate is fetched


def terms(student: dict, tutor: dict | None, tutor_courses: list[str], rates: dict, default_admin: int,
          idr_per_ntd: float, typed_price: int | None = None) -> dict:
    """Price, admin fee and the tutor's fee per session, in rupiah, exactly like Excel (Setup X, Records M/N):
    price: typed on the lesson > the student's own > the course rate (subject x class type);
    admin fee: the student's own (0 = none) > 0 for an admin-free tutor > the course rate's > the default.
    A student paying in NTD has their own price and admin fee in NTD (times the rate); course rates stay rupiah."""
    fx = idr_per_ntd if student.get("price_currency") == "NTD" else 1.0
    subject = student.get("subject") or (tutor_courses[0] if len(tutor_courses) == 1 else "")
    rate_price, rate_admin = rates.get((subject, student.get("class_type") or ""), (None, None))
    if typed_price is not None:
        price = typed_price * fx
    elif student.get("price") is not None:
        price = student["price"] * fx
    else:
        price = rate_price
    if student.get("admin_fee") is not None:
        admin = student["admin_fee"] * fx
    elif tutor and tutor.get("admin_fee_free"):
        admin = 0
    elif rate_admin is not None:
        admin = rate_admin
    else:
        admin = default_admin
    price = None if price is None else round(price)
    admin = round(admin)
    return {"subject": subject, "price": price, "admin_fee": admin,
            "tutor_fee": None if price is None else price - admin}


# ---------------------------------------------------------------- exchange rate (one stored rate per day)

def current_rate(db, fetch=True) -> dict:
    """Today's rate: the stored one, else fetched once (3 s timeout), else the last stored, else a fallback."""
    today = datetime.now(timezone.utc).date().isoformat()
    row = db.one("SELECT * FROM rates WHERE day = ?", today)
    if row:
        return {"idr_per_ntd": float(row["idr_per_ntd"]), "day": row["day"], "source": row["source"]}
    if fetch:
        try:
            with urllib.request.urlopen(RATE_URL, timeout=3) as r:
                data = json.load(r)
            value = float(data["rates"]["IDR"])
            db.run("INSERT INTO rates (day, idr_per_ntd, fetched_at, source) VALUES (?, ?, ?, ?) "
                   "ON CONFLICT (day) DO NOTHING", today, f"{value:.4f}", now_utc(), RATE_SOURCE)
            db.commit()
            return {"idr_per_ntd": value, "day": today, "source": RATE_SOURCE}
        except Exception:                       # offline or the service is down: keep working with the last rate
            db.rollback()
    last = db.one("SELECT * FROM rates ORDER BY day DESC LIMIT 1")
    if last:
        return {"idr_per_ntd": float(last["idr_per_ntd"]), "day": last["day"], "source": last["source"]}
    return {"idr_per_ntd": FALLBACK_IDR_PER_NTD, "day": None, "source": None}


def convert(amount: float, from_cur: str, to_cur: str, idr_per_ntd: float) -> float:
    if from_cur == to_cur:
        return amount
    return amount * idr_per_ntd if from_cur == "NTD" else amount / idr_per_ntd


def fmt(amount, currency: str, lang: str = "en") -> str:
    """Rp 45.000 (Indonesian) / Rp 45,000 (English); NT$ 400."""
    if amount is None or amount == "":
        return "—"
    text = f"{round(amount):,}"
    if lang == "id":
        text = text.replace(",", ".")
    return f"{SYMBOL[currency]} {text}"


def parse_amount(text: str) -> int | None:
    """'45.000', '45,000', 'Rp 45000' -> 45000. Empty -> None. Raises ValueError for anything else."""
    cleaned = (text or "").replace("Rp", "").replace("NT$", "").replace(".", "").replace(",", "").strip()
    if not cleaned:
        return None
    if not cleaned.lstrip("-").isdigit():
        raise ValueError(text)
    return int(cleaned)


def local_time(iso_utc: str | None, tz: str) -> str:
    """'2026-11-25T12:00:00+00:00' shown in GMT+7 / GMT+8 as '25 Nov 2026, 19:00'."""
    if not iso_utc:
        return "—"
    hours = 8 if tz == "+8" else 7
    t = datetime.fromisoformat(iso_utc).astimezone(timezone(timedelta(hours=hours)))
    return t.strftime("%d %b %Y, %H:%M").lstrip("0")


_MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                            "nov", "dec"))}
_MONTHS.update({"mei": 5, "agu": 8, "agt": 8, "okt": 10, "des": 12})          # Indonesian short names


def parse_day(text: str) -> str:
    """'25 Nov 2026', '25 November 2026', '25 Agustus 2026', '25/11/2026' (day first), '2026-11-25' -> ISO.
    Raises ValueError when it is not a real date."""
    import re
    from datetime import date
    s = (text or "").strip().lower().replace(",", " ")
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = int(m[1]), int(m[2]), int(m[3])
    else:
        m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})", s)
        if m:
            d, mo, y = int(m[1]), int(m[2]), int(m[3])
        else:
            m = re.fullmatch(r"(\d{1,2})\s+([a-z]+)\.?\s+(\d{4})", s)
            if not m or m[2][:3] not in _MONTHS:
                raise ValueError(text)
            d, mo, y = int(m[1]), _MONTHS[m[2][:3]], int(m[3])
    return date(y, mo, d).isoformat()


def nice_date(iso_day: str | None) -> str:
    """'2026-11-25' -> '25 Nov 2026' (never 11/25)."""
    if not iso_day:
        return "—"
    return datetime.fromisoformat(iso_day).strftime("%d %b %Y").lstrip("0")
