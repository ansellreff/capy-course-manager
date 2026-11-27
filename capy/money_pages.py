"""Money pages (milestone 6): this month, the year, per student, who still owes. Admin tutor only. The numbers are
worked out in money_overview with the Excel's own rules (RECORDS O, P, Q; rows 114-126). For Excel there is no
separate file: the money overview is the sheet CAPY BILLED MONEY of the one updated Excel copy (excel_money)."""
import re

from flask import Blueprint, abort, g, render_template, request, url_for

from .auth import login_required
from .db import get_db
from .expenses import month_view, year_view
from .money_overview import month_details, month_money, owing, per_account, per_student, today_of, year_money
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
    mm = month_money(db, r, m, today_of(g.tz))
    return render_template("money_month.html", month=m, label=label(m), mm=mm,
                           ex=month_view(db, m, g.rate["idr_per_ntd"], mm["kept"]),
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
    ym = year_money(db, r, y)
    ex = year_view(db, y, g.rate["idr_per_ntd"], {mm: ym["table"][mm]["kept"] for mm in ym["months"]})
    return render_template("money_year.html", year=y, ym=ym, ex=ex, accounts=per_account(db, r, y),
                           years=years, month_label=lambda mm: month_name(mm, g.lang)[:3])


@bp.get("/money/details")
@login_required("admin")
def details():
    """How the month's numbers add up: CapyCourse kept (billed − teachers' pay) per tutor, per subject and row by
    row, then − expenses = net income; and every payment behind 'received'. Every number on the Money pages links
    here (or to its own page)."""
    db = get_db()
    m = checked_month(request.args.get("month"))
    r = rules(db)
    marks = month_marks(tutor_months(db, r))
    d = month_details(db, r, m)
    return render_template("money_details.html", month=m, label=label(m), d=d,
                           ex=month_view(db, m, g.rate["idr_per_ntd"], d["total"]["kept"]), now=this_month(),
                           marks=marks, years=picker_years(marks, m, this_month()),
                           link=lambda x: url_for("money.details", month=x))


@bp.get("/money/expenses")
@login_required("admin")
def expenses():
    """Operating expenses of a month (milestone 8): the list, per category, the total and the net income."""
    db = get_db()
    m = checked_month(request.args.get("month"))
    r = rules(db)
    marks = month_marks(tutor_months(db, r))
    kept = month_money(db, r, m, today_of(g.tz))["kept"]
    return render_template("money_expenses.html", month=m, label=label(m), kept=kept,
                           ex=month_view(db, m, g.rate["idr_per_ntd"], kept), now=this_month(), marks=marks,
                           years=picker_years(marks, m, this_month()),
                           link=lambda x: url_for("money.expenses", month=x))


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


@bp.get("/money/owing")
@login_required("admin")
def who_owes():
    """Who still owes (from the start date). Reminders are sent from one place only: Payments → Reminders."""
    db = get_db()
    people = owing(db, rules(db))
    return render_template("money_owing.html", people=people, total=sum(p["amount"] for p in people))