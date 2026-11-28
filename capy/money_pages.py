"""The Finance area (owner, 27 Nov 2026: one area, one shared period, professional finance terms): Overview, Revenue,
Receivables, Expenses, Cash & accounts. Admin tutor only. Every tab reads the same period (?period=2026-11 for a
month, ?period=2026 for a year) and every figure links to the tab that explains it. The numbers come from
money_overview with the Excel's own rules (RECORDS O, P, Q, T; rows 114-130); in Excel the same figures are the sheet
CAPY FINANCE of the one updated Excel copy (excel_money), downloaded only on the Data page.
Words: docs/FINANCE_TERMS.md (the app's words, the Excel's words and RECORDS' own words)."""
import re

from flask import Blueprint, g, redirect, render_template, request, url_for

from .auth import login_required
from .db import get_db
from .expenses import month_view, year_view
from .money_overview import (breakdown, per_account, per_student, period_money, prepaid, received_in, receivables,
                             today_of, year_money)
from .tutor_pay import Rules, month_marks, month_name, picker_years, tutor_months
from .tutor_pay_pages import checked_month, label, this_month

bp = Blueprint("money", __name__)
TABS = ("overview", "revenue", "receivables", "expenses", "cash")


def rules(db) -> Rules:
    return Rules.from_db(db, g.rate["idr_per_ntd"])


def period() -> dict:
    """The period every Finance tab shares: a month ('2026-11') or a year ('2026'). The old ?month= / ?year= links
    still work."""
    value = request.args.get("period") or request.args.get("month") or request.args.get("year") or this_month()
    if re.fullmatch(r"\d{4}", value):
        return {"kind": "year", "value": value, "year": value, "month": None, "label": value}
    m = checked_month(value)                                   # 404 for anything else
    return {"kind": "month", "value": m, "year": m[:4], "month": m, "label": label(m)}


def head(db, r, here: str, per: dict, **extra) -> dict:
    """What the shared header needs: the tab, the period, its picker (month grid or years) and the links that keep the
    period (and the tab's own choices) when moving."""
    marks = month_marks(tutor_months(db, r))
    now = this_month()
    endpoint = f"money.{here}"
    years = [str(y) for y in picker_years(marks, per["month"] or f"{per['year']}-01", now)]
    month_of_year = now if now[:4] == per["year"] else f"{per['year']}-01"
    return {"here": here, "per": per, "now": now, "marks": marks, "years": years,
            "link": lambda x: url_for(endpoint, period=x, **extra),
            "tab_link": lambda tab: url_for(f"money.{tab}", period=per["value"]),
            "month_link": url_for(endpoint, period=per["month"] or month_of_year, **extra),
            "year_link": url_for(endpoint, period=per["year"], **extra)}


@bp.get("/money")
@login_required("admin")
def overview():
    """Key figures, the income statement (a month: one column; a year: 12 months), operating figures, cash."""
    db = get_db()
    per, r = period(), rules(db)
    today = today_of(g.tz)
    pm = period_money(db, r, per["value"], today)
    rate = g.rate["idr_per_ntd"]
    ex = month_view(db, per["value"], rate, pm["kept"])
    ym = ex_year = None
    if per["kind"] == "year":
        ym = year_money(db, r, per["year"])
        ex_year = year_view(db, per["year"], rate, {mm: ym["table"][mm]["kept"] for mm in ym["months"]})
    return render_template("finance_overview.html", pm=pm, ex=ex, ym=ym, ex_year=ex_year,
                           accounts=per_account(db, r), month_label=lambda mm: month_name(mm, g.lang)[:3],
                           **head(db, r, "overview", per))


@bp.get("/money/revenue")
@login_required("admin")
def revenue():
    """Revenue − tutor fees = gross profit, by tutor / subject / student, and every transaction (a month)."""
    db = get_db()
    per, r = period(), rules(db)
    view = request.args.get("view", "tutor")
    if view not in ("tutor", "subject", "student", "rows"):
        view = "tutor"
    if view == "rows" and per["kind"] == "year":
        view = "tutor"                                         # every transaction: one month at a time
    d = breakdown(db, r, per["value"])
    return render_template("finance_revenue.html", d=d, view=view,
                           students=per_student(db, r, per["value"]) if view == "student" else [],
                           view_link=lambda v: url_for("money.revenue", period=per["value"], view=v),
                           **head(db, r, "revenue", per, view=view))


@bp.get("/money/receivables", endpoint="receivables")
@login_required("admin")
def receivables_page():
    """Outstanding per student with the age of each lesson; reminders are sent from one place (Payments →
    Reminders). scope=all: every open item, not only the period's."""
    db = get_db()
    per, r = period(), rules(db)
    scope = "all" if request.args.get("scope") == "all" else "period"
    rec = receivables(db, r, today_of(g.tz), "" if scope == "all" else per["value"])
    return render_template("finance_receivables.html", rec=rec, scope=scope,
                           scope_link=lambda s: url_for("money.receivables", period=per["value"],
                                                        scope=s if s == "all" else None),
                           **head(db, r, "receivables", per, scope=scope if scope == "all" else None))


@bp.get("/money/expenses")
@login_required("admin")
def expenses():
    """Operating expenses of a month or a year: the list, per category, total, and net income."""
    db = get_db()
    per, r = period(), rules(db)
    kept = period_money(db, r, per["value"], today_of(g.tz))["kept"]
    return render_template("finance_expenses.html", kept=kept,
                           ex=month_view(db, per["value"], g.rate["idr_per_ntd"], kept),
                           **head(db, r, "expenses", per))


@bp.get("/money/cash")
@login_required("admin")
def cash():
    """The bank balances (starting balance + deposits − withdrawals = current balance; each month's end balance of the
    period's year), cash received in the period (every payment, per account), prepaid lessons and unpaid no-shows."""
    db = get_db()
    per, r = period(), rules(db)
    today = today_of(g.tz)
    pm = period_money(db, r, per["value"], today)
    from .money_overview import month_end_balances
    return render_template("finance_cash.html", pm=pm, got=received_in(db, r, per["value"]),
                           ahead=prepaid(db, r, per["value"], today), accounts=per_account(db, r),
                           month_end=month_end_balances(db, r, str(per["year"]), today), month_name=month_name,
                           this_month=today.isoformat()[:7], **head(db, r, "cash", per))


# ---------------------------------------------------------------- the addresses of 0.8-0.10 (no link breaks)

@bp.get("/money/year")
@login_required("admin")
def old_year():
    return redirect(url_for("money.overview", period=request.args.get("year") or this_month()[:4]))


@bp.get("/money/students")
@login_required("admin")
def old_students():
    return redirect(url_for("money.revenue", period=request.args.get("month") or request.args.get("year"),
                            view="student"))


@bp.get("/money/owing")
@login_required("admin")
def old_owing():
    return redirect(url_for("money.receivables", scope="all"))


@bp.get("/money/details")
@login_required("admin")
def old_details():
    return redirect(url_for("money.revenue", period=request.args.get("month")))
