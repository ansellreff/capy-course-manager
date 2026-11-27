"""Tutors' pay pages (milestone 4). Who sees what (owner, Q2a): the admin tutor sees every tutor; a tutor sees only
their own months, salary payments and slips ("My pay"), without the admin tutor's own notes and accounts; students
never see it."""
import re

from flask import Blueprint, abort, g, render_template, request, url_for

from . import schedule
from .auth import login_required
from .db import get_db
from .i18n import LANGS, t_in
from .tutor_pay import (Rules, items, month_marks, month_name, month_overview, picker_years, salary_payments,
                        short_date, slip, start_month, still_to_pay, student_payments, summary, tutor_months,
                        year_of)

bp = Blueprint("tutorpay", __name__)
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def this_month() -> str:
    return schedule.today_in(g.tz).isoformat()[:7]


def checked_month(month: str | None) -> str:
    if month is None:
        return this_month()
    if not MONTH.match(month):
        abort(404)
    return month


def my_tutor_id(db):
    return db.value("SELECT id FROM tutors WHERE user_id = ?", g.user["id"])


def may_see(db, tutor_id: int) -> bool:
    if g.user["role"] == "admin":
        return True
    return g.user["role"] == "tutor" and my_tutor_id(db) == tutor_id


def tutor_row(db, tutor_id: int) -> dict:
    row = db.one("SELECT t.*, u.name, u.active, u.is_practice FROM tutors t JOIN users u ON u.id = t.user_id "
                 "WHERE t.id = ?", tutor_id)
    if not row:
        abort(404)
    row["courses"] = [r["subject"] for r in db.all("SELECT subject FROM tutor_courses WHERE tutor_id = ? ORDER BY id",
                                                    tutor_id)]
    return row


def label(month: str) -> str:
    return f"{month_name(month, g.lang)} {month[:4]}"


@bp.get("/tutor-pay")
@login_required("admin")
def month():
    db = get_db()
    m = checked_month(request.args.get("month"))
    rules = Rules.from_db(db, g.rate["idr_per_ntd"])
    rows = month_overview(db, rules, m)
    total = {k: sum(r[k] for r in rows) for k in ("sessions", "salary", "paid", "left")}
    months = tutor_months(db, rules)
    marks = month_marks(months)
    return render_template("tutor_pay_month.html", rows=rows, month=m, label=label(m), total=total,
                           now=this_month(), marks=marks, years=picker_years(marks, m, this_month()),
                           link=lambda x: url_for("tutorpay.month", month=x),
                           owed=still_to_pay(db, rules, this_month(), months), before_start=m < start_month(db))


@bp.get("/tutor-pay/<int:tutor_id>/<month>")
@login_required("admin", "tutor")
def tutor_month(tutor_id, month):
    db = get_db()
    month = checked_month(month)
    if not may_see(db, tutor_id):
        abort(403)
    tutor = tutor_row(db, tutor_id)
    rules = Rules.from_db(db, g.rate["idr_per_ntd"])
    rows = items(db, rules, month, tutor_id).get(tutor_id, [])
    pays = salary_payments(db, month, tutor_id).get(tutor_id, [])
    sl = slip(tutor, rows, pays, month, rules.rate, g.lang)
    marks = month_marks(tutor_months(db, rules, tutor_id))
    return render_template("tutor_pay_tutor.html", tutor=tutor, month=month, label=label(month), rows=rows,
                           pays=pays, s=summary(rows, pays, month >= start_month(db)), slip=sl,
                           students=student_payments(sl["lines"]), now=this_month(), marks=marks,
                           years=picker_years(marks, month, this_month()),
                           link=lambda x: url_for("tutorpay.tutor_month", tutor_id=tutor_id, month=x),
                           admin=g.user["role"] == "admin")


@bp.get("/tutor-pay/<int:tutor_id>/<month>/slip")
@login_required("admin", "tutor")
def slip_page(tutor_id, month):
    """The salary slip, like the Excel slip, in English or Indonesian (switch on the page; default: yours)."""
    db = get_db()
    month = checked_month(month)
    if not may_see(db, tutor_id):
        abort(403)
    lang = request.args.get("lang", g.lang)
    if lang not in LANGS:
        lang = g.lang
    tutor = tutor_row(db, tutor_id)
    rules = Rules.from_db(db, g.rate["idr_per_ntd"])
    rows = items(db, rules, month, tutor_id).get(tutor_id, [])
    pays = salary_payments(db, month, tutor_id).get(tutor_id, [])
    sl = slip(tutor, rows, pays, month, rules.rate, lang)
    return render_template("slip.html", month=month, **slip_view(db, lang, tutor, sl),
                           back=url_for("tutorpay.tutor_month", tutor_id=tutor_id, month=month),
                           can_design=g.user["role"] == "admin")


SLIP_LINES = 25                       # the Excel slip's table has 25 lines (B15:F39); the app's shows as many


def slip_view(db, lang: str, tutor: dict, sl: dict, values: dict | None = None) -> dict:
    """What the slip template needs, in the slip's own language: the school, the brand, the layout (saved, or the
    designer's `values`), and the empty lines that fill the table like the Excel's."""
    from .brand import brand
    from .edit import Settings, SlipLayout
    from .slip_layout import layout
    lay = layout(values if values is not None else SlipLayout().load(db))
    return {"sl": sl, "lang": lang, "school": Settings().all_values(db), "br": brand(db), "lay": lay,
            "pad": max(0, SLIP_LINES - len(sl["lines"])), "st": lambda k, **v: t_in(lang, k, **v),
            "sd": lambda d: short_date(d, lang), "tutor": tutor}


@bp.get("/my-pay")
@login_required("tutor")
def my_pay():
    db = get_db()
    tid = my_tutor_id(db)
    if not tid:
        abort(404)
    year = request.args.get("year", this_month()[:4])
    if not re.fullmatch(r"\d{4}", year):
        abort(404)
    rules = Rules.from_db(db, g.rate["idr_per_ntd"])
    months = year_of(db, rules, tid, year)
    if not any(r["month"] == this_month() for r in months) and year == this_month()[:4]:
        months.insert(0, {"month": this_month(), **summary([], [])})
    for r in months:
        r["label"] = label(r["month"])
    marks = month_marks(tutor_months(db, rules, tid))
    years = [str(y) for y in picker_years(marks, this_month(), f"{year}-01")]
    return render_template("my_pay.html", months=months, year=year, tutor_id=tid, years=years)
