"""Money pages (milestone 6): this month, the year, per student, who still owes, the Excel download. Admin tutor
only. The numbers are worked out in money_overview with the Excel's own rules (RECORDS O, P, Q; rows 114-126)."""
import re
from io import BytesIO
from urllib.parse import quote

from flask import Blueprint, abort, g, render_template, request, send_file, url_for

from .auth import login_required
from .db import get_db
from .i18n import LANGS, t_in
from .money_overview import month_lessons, month_money, owing, per_account, per_student, today_of, year_money
from .tutor_pay import Rules, month_marks, month_name, picker_years, tutor_months
from .tutor_pay_pages import MONTH, checked_month, label, this_month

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


@bp.get("/money/export.xlsx")
@login_required("admin")
def export_xlsx():
    """Download for Excel: a NEW workbook (never the owner's), with the month (or the year): the summary with the
    Excel's own row labels, the lessons behind it, per student and per account."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    db = get_db()
    r = rules(db)
    m = request.args.get("month")
    y = m[:4] if m and MONTH.match(m) else checked_year(request.args.get("year"))
    lang = g.lang
    tx = lambda k, **v: t_in(lang, k, **v)
    wb = Workbook()
    bold = Font(bold=True)
    money_fmt = '"Rp "#,##0;-"Rp "#,##0'

    def sheet(ws, head, rows, money_cols=()):
        ws.append(head)
        for c in ws[1]:
            c.font = bold
        for row in rows:
            ws.append(row)
        for col in money_cols:
            for cell in ws.iter_cols(min_col=col, max_col=col, min_row=2):
                for c in cell:
                    c.number_format = money_fmt
        for i, _ in enumerate(head, start=1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = 18

    keys = ("billed", "pay", "bonus", "kept", "sessions", "tutors", "students", "salaries_paid", "still_to_pay")
    if m and MONTH.match(m):
        mm = month_money(db, r, m, today_of(g.tz))
        ws = wb.active
        ws.title = tx("money.sheet_summary")
        sheet(ws, [tx("money.line_head"), label(m)],
              [[tx(f"money.line.{k}"), mm[k]] for k in keys]
              + [[tx("money.received"), mm["received"]], [tx("money.ahead"), mm["ahead"]],
                 [tx("money.owed"), mm["owed"]]], money_cols=(2,))
        lessons = month_lessons(db, r, m)
        sheet(wb.create_sheet(tx("money.sheet_lessons")),
              [tx("field.day"), tx("field.tutor_id"), tx("field.student_id"), tx("tutorpay.kind"), tx("field.subject"),
               tx("field.sessions"), tx("money.price"), tx("money.line.billed"), tx("money.line.pay"),
               tx("money.line.kept"), tx("money.paid"), tx("field.paid_into"), tx("money.received_on")],
              [[x["day"], x["tutor"], x["student"], x["kind"], x["subject"], x["sessions"], x["price"], x["billed"],
                x["pay"], x["kept"], tx("yes") if x["student_paid"] else ("" if x["student_paid"] is None else tx("no")),
                x["paid_into"] or "", x["received_on"] or ""] for x in lessons], money_cols=(7, 8, 9, 10))
        prefix, name = m, f"capycourse_money_{m}.xlsx"
    else:
        ym = year_money(db, r, y)
        ws = wb.active
        ws.title = tx("money.sheet_summary")
        sheet(ws, [tx("money.line_head")] + [month_name(x, lang) for x in ym["months"]] + [tx("money.total")],
              [[tx(f"money.line.{k}")] + [ym["table"][x][k] for x in ym["months"]] + [ym["total"][k]] for k in keys],
              money_cols=range(2, 15))
        prefix, name = y, f"capycourse_money_{y}.xlsx"
    sheet(wb.create_sheet(tx("money.sheet_students")),
          [tx("field.student_id"), tx("money.lessons"), tx("field.sessions"), tx("money.line.billed"), tx("money.paid"),
           tx("money.owed")],
          [[s["name"], s["lessons"], s["sessions"], s["billed"], s["paid"], s["owed"]]
           for s in per_student(db, r, prefix)], money_cols=(4, 5, 6))
    sheet(wb.create_sheet(tx("money.sheet_accounts")),
          [tx("money.account"), tx("money.in"), tx("money.out"), tx("money.net")],
          [[a["account"] or "—", a["in"], a["out"], a["net"]] for a in per_account(db, r, y)], money_cols=(2, 3, 4))
    out = BytesIO()
    wb.save(out)
    out.seek(0)
    return send_file(out, as_attachment=True, download_name=name,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
