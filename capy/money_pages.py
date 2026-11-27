"""Money pages (milestone 6): this month, the year, per student, who still owes. Admin tutor only. The numbers are
worked out in money_overview with the Excel's own rules (RECORDS O, P, Q; rows 114-126). For Excel there is no
separate file: the money overview is the sheet CAPY BILLED MONEY of the one updated Excel copy (excel_money)."""
import re
from urllib.parse import quote

from flask import Blueprint, abort, g, render_template, request, url_for

from .auth import login_required
from .db import get_db
from .i18n import LANGS, t_in
from .money_overview import month_money, owing, per_account, per_student, today_of, year_money
from .tutor_pay import Rules, month_marks, month_name, picker_years, tutor_months
from .tutor_pay_pages import checked_month, label, this_month

bp = Blueprint("money", __name__)


def rules(db) -> Rules:
    return Rules.from_db(db, g.rate["idr_per_ntd"])


def checked_year(year: str | None) -> str:
    year = year or this_month()[:4]
    if not re.fullmatch(r"\d{4}", year):
        abort(404)
    return year


@bp.get("/money")
@login_required("admin")
def month():
    db = get_db()
    m = checked_month(request.args.get("month"))
    r = rules(db)
    marks = month_marks(tutor_months(db, r))
    return render_template("money_month.html", month=m, label=label(m), mm=month_money(db, r, m, today_of(g.tz)),
                           accounts=per_account(db, r, m[:4]), now=this_month(), marks=marks,
                           years=picker_years(marks, m, this_month()), link=lambda x: url_for("money.month", month=x))


@bp.get("/money/year")
@login_required("admin")
def year():
    db = get_db()
    y = checked_year(request.args.get("year"))
    r = rules(db)
    marks = month_marks(tutor_months(db, r))
    years = [str(x) for x in picker_years(marks, this_month(), f"{y}-01")]
    return render_template("money_year.html", year=y, ym=year_money(db, r, y), accounts=per_account(db, r, y),
                           years=years, month_label=lambda mm: month_name(mm, g.lang)[:3])


@bp.get("/money/students")
@login_required("admin")
def students():
    db = get_db()
    m = request.args.get("month")
    y = request.args.get("year")
    if m:
        m = checked_month(m)
        prefix, title = m, label(m)
    else:
        prefix = title = checked_year(y)
    return render_template("money_students.html", rows=per_student(db, rules(db), prefix), prefix=prefix,
                           title=title, month=m)


def reminder_text(person: dict, lang: str, school: str) -> str:
    """A friendly WhatsApp reminder: which lessons, how much (the start of milestone 7's reminders)."""
    from .money import fmt, nice_date
    lines = "\n".join(f"- {nice_date(x['day'])} · {x['subject'] or ''} {('· ' + x['tutor']) if x['tutor'] else ''}: "
                      f"{fmt(x['value'], 'IDR', lang)}" for x in person["lessons"])
    return t_in(lang, "money.reminder_message", name=person["name"], school=school, lessons=lines,
                amount=fmt(person["amount"], "IDR", lang))


@bp.get("/money/owing")
@login_required("admin")
def who_owes():
    from .brand import brand
    from .live import wa_number
    db = get_db()
    people = owing(db, rules(db))
    school = brand(db)["school_name"]
    for p in people:
        lang = p.get("lang") if p.get("lang") in LANGS else "id"
        text = reminder_text(p, lang, school)
        number = wa_number(p.get("phone"))
        p["wa"] = f"https://wa.me/{number}?text={quote(text)}" if number else f"https://wa.me/?text={quote(text)}"
        p["text"] = text
    return render_template("money_owing.html", people=people, total=sum(p["amount"] for p in people))
