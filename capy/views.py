"""The pages. Who sees what: admin tutor = everything; tutor = their own students; student = their own page."""
import json
import os
import re

from flask import (Blueprint, Response, abort, flash, g, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import VERSION
from .auth import MIN_PASSWORD, login_required
from .db import get_db
from . import schedule as sched
from .edit import ENTITIES, ONE_RECORD, STATUSES, allowed, fingerprint, preview_rows, read_form, save_change, undo
from .i18n import LANGS, t
from .money import CURRENCIES, DEFAULT_ADMIN_FEE, terms
from .payments import noshow_cutoff, pay_state

bp = Blueprint("main", __name__)
ROOT = os.path.dirname(os.path.dirname(__file__))


# ---------------------------------------------------------------- shared lookups (automatic values)

def rate_table(db) -> dict:
    return {(r["subject"], r["class_type"]): (r["price"], r["admin_fee"])
            for r in db.all("SELECT * FROM course_rates")}


def tutor_courses(db) -> dict:
    out = {}
    for r in db.all("SELECT tutor_id, subject FROM tutor_courses ORDER BY id"):
        out.setdefault(r["tutor_id"], []).append(r["subject"])
    return out


def students_query(db, where="1 = 1", *args) -> list[dict]:
    """Courses (one row per person + tutor, like the Excel's Students list), with the person's details and the
    automatic price / admin fee / tutor's fee (`terms`)."""
    rows = db.all("SELECT s.*, u.name, u.code, u.email, u.phone, u.level, u.address, u.birth_date, u.full_name, u.line_id, "
                  "tu.name AS tutor_name, t.admin_fee_free "
                  "FROM students s JOIN users u ON u.id = s.user_id "
                  "LEFT JOIN tutors t ON t.id = s.tutor_id LEFT JOIN users tu ON tu.id = t.user_id "
                  f"WHERE {where} ORDER BY u.name, tu.name", *args)
    rates, courses = rate_table(db), tutor_courses(db)
    default_admin = int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE))
    for r in rows:
        tutor = {"admin_fee_free": r["admin_fee_free"]} if r["tutor_id"] else None
        r["terms"] = terms(r, tutor, courses.get(r["tutor_id"], []), rates, default_admin, g.rate["idr_per_ntd"])
    return rows


def person_status(courses: list[dict]) -> str:
    """A person's overall status: active if any course is active, else on break if any is, else stopped."""
    found = {c["status"] for c in courses}
    if not courses or "active" in found:
        return "active"
    return "break" if "break" in found else "stopped"


def people_query(db, where="1 = 1", *args) -> list[dict]:
    """Students (one account each, also used by the parents), each with their courses."""
    # 0.15: a person whose courses were all joined into another (same full name) is not listed; kept, with a note
    people = db.all(f"SELECT * FROM users u WHERE u.role = 'student' AND {where} AND NOT (COALESCE(u.active, 1) = 0 "
                    "AND COALESCE(u.note, '') LIKE '%[joined into student #%') ORDER BY u.name", *args)
    courses = {}
    for c in students_query(db):
        courses.setdefault(c["user_id"], []).append(c)
    for p in people:
        p["courses"] = courses.get(p["id"], [])
        p["status"] = person_status(p["courses"])
    return people


def tutors_query(db, where="1 = 1", *args) -> list[dict]:
    rows = db.all("SELECT t.*, u.name, u.code, u.email, u.phone, u.active, "
                  "(SELECT COUNT(*) FROM students s WHERE s.tutor_id = t.id AND s.status != 'stopped') AS n_students "
                  f"FROM tutors t JOIN users u ON u.id = t.user_id WHERE {where} ORDER BY u.active DESC, u.name",
                  *args)
    courses = tutor_courses(db)
    for r in rows:
        r["courses"] = courses.get(r["id"], [])
    return rows


def my_tutor_id(db) -> int | None:
    return db.value("SELECT id FROM tutors WHERE user_id = ?", g.user["id"])


# ---------------------------------------------------------------- home

@bp.get("/")
@login_required()
def home():
    db = get_db()
    role = g.user["role"]
    sched.keep_ahead(db, g.tz)
    where, args = lesson_scope(db)
    first, last = day_window(sched.today_in(g.tz))
    today = shown(sched.lessons(db, f"{where} AND l.start_utc >= ? AND l.start_utc < ?", *args, first, last))
    n_to_report = len(to_report_rows(db))
    if role == "admin":
        people = people_query(db)
        stats = {"active": sum(p["status"] == "active" and bool(p["courses"]) for p in people),
                 "break": sum(p["status"] == "break" for p in people),
                 "no_tutor": students_query(db, "s.tutor_id IS NULL AND s.status != 'stopped'"),
                 "tutors": tutors_query(db, "u.active = 1")}
        declined = shown(sched.lessons(db, "l.reply = 'declined' AND l.status = 'scheduled' AND l.start_utc >= ?",
                                       sched.utc_now()))
        now, cutoff = sched.utc_now(), noshow_cutoff(db)
        month = sched.today_in(g.tz).isoformat()[:7]
        pay = {"proofs": db.value("SELECT COUNT(*) FROM payments WHERE status = 'pending'"),
               "unpaid": db.value("SELECT COUNT(*) FROM lessons WHERE status = 'scheduled' AND pay_status IS NULL "
                                  "AND attendance IS NULL AND start_utc > ?", now),
               "noshow": db.value("SELECT COUNT(*) FROM lessons WHERE status = 'scheduled' AND attendance IS NULL "
                                  "AND COALESCE(pay_status, '') != 'paid' AND start_utc <= ?", cutoff) if cutoff else 0,
               "paid": db.value("SELECT COUNT(*) FROM lessons WHERE pay_status = 'paid' AND paid_at LIKE ?",
                                month + "%")}
        from .tutor_pay import Rules, still_to_pay
        owed = still_to_pay(db, Rules.from_db(db, g.rate["idr_per_ntd"]), month)
        from .selfcheck import check_and_tell
        check = check_and_tell(db, sched.today_in(g.tz))        # once a day (online also by the daily timer)
        from .reminders import overdue
        n_overdue = len(overdue(db, Rules.from_db(db, g.rate["idr_per_ntd"]), sched.today_in(g.tz)))
        from .onedrive_sync import config as onedrive_config           # 0.17: the red card when it needs you
        return render_template("home_admin.html", stats=stats, today=today, n_to_report=n_to_report,
                               declined=declined, n_proofs=pay["proofs"], pay=pay, owed=owed, check=check,
                               n_overdue=n_overdue, onedrive=onedrive_config(db))
    if role == "tutor":
        tid = my_tutor_id(db)
        from .tutor_pay import Rules, items, salary_payments, summary
        month = sched.today_in(g.tz).isoformat()[:7]
        rules = Rules.from_db(db, g.rate["idr_per_ntd"])
        mine = summary(items(db, rules, month, tid).get(tid, []), salary_payments(db, month, tid).get(tid, [])) \
            if tid else None
        from .free_slots import tutor_week
        load = tutor_week(db, tid, sched.week_start(sched.today_in(g.tz)), g.tz) if tid else None
        from .learning import to_score
        return render_template("home_tutor.html", today=today, n_to_report=n_to_report, my_month=mine, load=load,
                               n_to_score=to_score(db, tid) if tid else 0,
                               students=students_query(db, "s.tutor_id = ? AND s.status != 'stopped'", tid))
    mine = students_query(db, "s.user_id = ? AND s.status != 'stopped'", g.user["id"])
    coming = shown(sched.lessons(db, f"{where} AND l.start_utc >= ? AND l.status = 'scheduled'", *args,
                                 sched.utc_now()))[:3]
    from .payments import payable
    from .pay import my_overdue
    from .reminders import settings as rule_settings
    from .learning import to_do
    return render_template("home_student.html", courses=mine, coming=coming, n_tasks=to_do(db, g.user["id"]),
                           n_unpaid=len(payable(db, g.user["id"], g.tz)), overdue_days=my_overdue(db),
                           rule=rule_settings(db)["rule"])


# ---------------------------------------------------------------- tutors

@bp.get("/tutors")
@login_required("admin")
def tutors():
    return render_template("tutors.html", tutors=tutors_query(get_db()))


@bp.get("/tutors/<int:row_id>")
@login_required("admin")
def tutor(row_id):
    db = get_db()
    found = tutors_query(db, "t.id = ?", row_id)
    if not found:
        abort(404)
    from .free_slots import hours_of
    return render_template("tutor.html", tutor=found[0], hours=hours_of(db, row_id),
                           students=students_query(db, "s.tutor_id = ?", row_id))


# ---------------------------------------------------------------- students

@bp.get("/students")
@login_required("admin", "tutor")
def students():
    """Admin: people (one row each, with their courses). Tutor: their own courses (one row per student)."""
    db = get_db()
    status = request.args.get("status", "all")
    q = request.args.get("q", "").strip().lower()[:60]
    if g.user["role"] == "admin":
        rows = people_query(db)
        match = lambda r: q in r["name"].lower() or q in (r.get("full_name") or "").lower() or \
            any(q in (c["tutor_name"] or "").lower() or q in (c.get("nickname") or "").lower() for c in r["courses"])
    else:
        rows = students_query(db, "s.tutor_id = ?", my_tutor_id(db))
        match = lambda r: q in r["name"].lower() or q in (r.get("full_name") or "").lower()
    counts = {s: sum(r["status"] == s for r in rows) for s in STATUSES}
    counts["all"] = len(rows)
    if status in STATUSES:
        rows = [r for r in rows if r["status"] == status]
    if q:
        rows = [r for r in rows if match(r)]
    return render_template("students.html", rows=rows, status=status, counts=counts, q=q)


@bp.get("/students/<int:row_id>")
@login_required("admin", "tutor")
def student(row_id):
    """A person's page: their details, each course (tutor, prices, status, weekly times), coming lessons.
    A tutor sees only their own courses of that person."""
    db = get_db()
    person = db.one("SELECT * FROM users WHERE id = ? AND role = 'student'", row_id)
    if not person:
        abort(404)
    courses = students_query(db, "s.user_id = ?", row_id)
    if g.user["role"] == "tutor":
        courses = [c for c in courses if c["tutor_id"] == my_tutor_id(db)]
        if not courses:
            abort(403)
    sched.keep_ahead(db, g.tz)
    for c in courses:
        c["slots"] = db.all("SELECT * FROM slots WHERE student_id = ? ORDER BY active DESC, weekday, start_time",
                            c["id"])
    ids = [c["id"] for c in courses]
    marks = ", ".join("?" for _ in ids) or "NULL"
    coming = shown(sched.lessons(db, f"l.student_id IN ({marks}) AND l.start_utc >= ?", *ids, sched.utc_now()))[:8]
    return render_template("student.html", p=person, courses=courses, coming=coming,
                           status=person_status(courses))


# ---------------------------------------------------------------- schedule and lessons

def lesson_scope(db) -> tuple[str, list]:
    """The lessons this person may see: admin all, a tutor their own, a student their own."""
    role = g.user["role"]
    if role == "admin":
        return "1 = 1", []
    if role == "tutor":
        return "l.tutor_id = ?", [my_tutor_id(db)]
    return "l.student_id IN (SELECT id FROM students WHERE user_id = ?)", [g.user["id"]]       # all their courses


def shown(rows: list[dict]) -> list[dict]:
    """Add what the pages show: the day and time in the viewer's time zone, and the lesson's state."""
    from datetime import timedelta
    for r in rows:
        loc = sched.local(r["start_utc"], g.tz)
        r["local_day"] = loc.date()
        r["local_time"] = loc.strftime("%H:%M")
        r["local_end"] = (loc + timedelta(minutes=r["minutes"])).strftime("%H:%M")
        if "noshow_cutoff" not in g:
            g.noshow_cutoff = noshow_cutoff(get_db())
        r["state"] = sched.state(r, g.noshow_cutoff)
        r["pay"] = pay_state(r)
    payment_rule(rows)
    return rows


def payment_rule(rows: list[dict]):
    """The payment rule (milestone 7): lessons of a student overdue get 'overdue' (warn and pause); with 'pause' their
    coming lessons show 'Paused · payment overdue' (nothing is changed; they come back when paid)."""
    if not rows:
        return
    from .reminders import overdue, settings
    db = get_db()
    if "rule_conf" not in g:
        g.rule_conf = settings(db)
    if g.rule_conf["rule"] == "keep":
        return
    if "overdue_all" not in g:
        from .tutor_pay import Rules
        g.overdue_all = overdue(db, Rules.from_db(db, g.rate["idr_per_ntd"]), sched.today_in(g.tz))
    now = sched.utc_now()
    for r in rows:
        r["overdue"] = r.get("student_user") in g.overdue_all
        if r["overdue"] and g.rule_conf["rule"] == "pause" and r["status"] == "scheduled" \
                and not r["attendance"] and r["start_utc"] > now:
            r["state"] = "paused_payment"


def day_window(day, days=1) -> tuple[str, str]:
    from datetime import timedelta
    return sched.to_utc(day.isoformat(), "00:00", g.tz), sched.to_utc((day + timedelta(days=days)).isoformat(),
                                                                       "00:00", g.tz)


def to_report_rows(db, limit=200) -> list[dict]:
    where, args = lesson_scope(db)
    return shown(sched.lessons(db, f"{where} AND l.status = 'scheduled' AND l.attendance IS NULL AND l.start_utc < ?",
                               *args, sched.utc_now(), order="l.start_utc DESC"))[:limit]


@bp.get("/schedule")
@login_required("admin", "tutor")
def schedule():
    from datetime import date, timedelta
    db = get_db()
    sched.keep_ahead(db, g.tz)
    try:
        picked = date.fromisoformat(request.args.get("week", ""))
    except ValueError:
        picked = sched.today_in(g.tz)
    monday = sched.week_start(picked)
    where, args = lesson_scope(db)
    tutor = request.args.get("tutor", "")
    if g.user["role"] == "admin" and tutor.isdigit():
        where, args = where + " AND l.tutor_id = ?", args + [int(tutor)]
    first, last = day_window(monday, 7)
    rows = shown(sched.lessons(db, f"{where} AND l.start_utc >= ? AND l.start_utc < ?", *args, first, last))
    days = [(monday + timedelta(days=i), [r for r in rows if r["local_day"] == monday + timedelta(days=i)])
            for i in range(7)]
    today = sched.today_in(g.tz)
    return render_template("schedule.html", days=days, monday=monday, today=today,
                           prev=(monday - timedelta(days=7)).isoformat(), next=(monday + timedelta(days=7)).isoformat(),
                           # the month chooser: a month opens the week of its first day
                           link=lambda m: url_for("main.schedule", week=f"{m}-01", tutor=tutor or None),
                           years=list(range(min(today.year, monday.year) - 1, max(today.year, monday.year) + 2)),
                           is_this_week=monday == sched.week_start(today),
                           tutors=tutors_query(db, "u.active = 1") if g.user["role"] == "admin" else [],
                           tutor=tutor, n_to_report=len(to_report_rows(db)), total=len(rows))


@bp.get("/to-report")
@login_required("admin", "tutor")
def to_report():
    return render_template("to_report.html", rows=to_report_rows(get_db()))


@bp.get("/lessons/<int:row_id>")
@login_required()
def lesson(row_id):
    db = get_db()
    where, args = lesson_scope(db)
    found = shown(sched.lessons(db, f"l.id = ? AND {where}", row_id, *args))
    if not found:
        abort(404 if not db.value("SELECT id FROM lessons WHERE id = ?", row_id) else 403)
    les = found[0]
    pay = None
    if g.user["role"] != "student":
        st = students_query(db, "s.id = ?", les["student_id"])
        if st:
            # the fee follows the tutor who teaches this lesson (a substitute's own admin-fee-free setting);
            # an empty subject still comes from the course's own tutor
            free = db.value("SELECT admin_fee_free FROM tutors WHERE id = ?", les["tutor_id"])
            tutor = {"admin_fee_free": free} if les["tutor_id"] else None
            courses = tutor_courses(db).get(st[0]["tutor_id"], [])
            tm = terms(st[0], tutor, courses, rate_table(db), int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE)),
                       g.rate["idr_per_ntd"], les["price"])
            pay = {"terms": tm, "sessions": sched.counts(les),
                   "total": None if tm["tutor_fee"] is None else tm["tutor_fee"] * sched.counts(les)}
    return render_template("lesson.html", les=les, pay=pay, started=les["start_utc"] < sched.utc_now(),
                           can_report=allowed(ENTITIES["report"], db, g.user, row_id),
                           can_reply=g.user["role"] == "student" and les["state"] in ("scheduled", "confirmed",
                                                                                      "declined"))


@bp.post("/lessons/<int:row_id>/share")
@login_required("admin", "tutor")
def share_report(row_id):
    """Share a lesson report with the student (milestone 7, N1): a ready WhatsApp message in the student's language
    (date, subject, tutor, attendance, topic, homework; the tutor's notes stay inside), to the student's phone."""
    from urllib.parse import quote
    from .db import now_utc
    from .i18n import t_in
    from .live import wa_number
    db = get_db()
    if not allowed(ENTITIES["report"], db, g.user, row_id):
        abort(403)
    found = sched.lessons(db, "l.id = ?", row_id)
    if not found or not found[0]["attendance"]:
        abort(404)
    les = found[0]
    person = db.one("SELECT phone, lang FROM users WHERE id = ?", les["student_user"]) or {}
    lang = person.get("lang") if person.get("lang") in LANGS else "id"
    text = t_in(lang, "share.message", name=les["student_name"], day=sched_day(les), subject=les["subject"] or "",
                tutor=les["tutor_name"] or "", attendance=t_in(lang, f"attendance.{les['attendance']}"),
                topic=les["topic"] or "—", homework=les["homework"] or "—")
    db.update("lessons", row_id, {"report_shared_at": now_utc()})
    db.commit()
    number = wa_number(person.get("phone"))
    return redirect(f"https://wa.me/{number}?text={quote(text)}" if number else f"https://wa.me/?text={quote(text)}")


# ---------------------------------------------------------------- the monthly student report (milestone 9)

def report_access(db, person_id: int):
    """Who may open a student's monthly report: the admin tutor (everything), a tutor of that student (only their
    lessons, no payments), the student (their own). -> tutor id to filter on (None = all) or abort 403."""
    role = g.user["role"]
    if role == "admin":
        return None
    if role == "student":
        if g.user["id"] != person_id:
            abort(403)
        return None
    tid = my_tutor_id(db)
    if not tid or not db.value("SELECT id FROM students WHERE user_id = ? AND tutor_id = ?", person_id, tid):
        abort(403)
    return tid


def report_month(arg: str | None) -> str:
    from .tutor_pay_pages import checked_month, this_month
    return checked_month(arg or this_month())


@bp.get("/students/<int:row_id>/report")
@login_required()
def monthly_report(row_id):
    """One student's month (A4, print / PDF), in English or Indonesian; payments can be hidden (?payments=0)."""
    from .i18n import t_in
    from .monthly_report import report
    from .slip_layout import load as slip_layout
    from .tutor_pay import Rules, month_name
    from .tutor_pay_pages import this_month
    db = get_db()
    tid = report_access(db, row_id)
    month = report_month(request.args.get("month"))
    rep = report(db, Rules.from_db(db, g.rate["idr_per_ntd"]), row_id, month, tid)
    if rep is None:
        abort(404)
    person_lang = rep["person"].get("lang") if rep["person"].get("lang") in LANGS else "id"
    lang = request.args.get("lang") if request.args.get("lang") in LANGS else (
        g.lang if g.user["role"] != "admin" else person_lang)
    show_money = rep["money"] is not None and request.args.get("payments") != "0"
    from .tutor_pay import picker_years
    years = picker_years({}, month, this_month())
    return render_template("monthly_report.html", rep=rep, month=month, lang=lang, langs=LANGS, show_money=show_money,
                           can_share=g.user["role"] != "student", lay=slip_layout(db),
                           rt=lambda key, **kw: t_in(lang, key, **kw),
                           label=f"{month_name(month, lang)} {month[:4]}", now=this_month(), years=years,
                           link=lambda m: url_for("main.monthly_report", row_id=row_id, month=m, lang=lang))


@bp.post("/students/<int:row_id>/report/share")
@login_required("admin", "tutor")
def monthly_report_share(row_id):
    """Share the month with the student by WhatsApp (their language: the attendance and where to open the report);
    marked "shared on" (Undo in the app's message)."""
    from urllib.parse import quote
    from .brand import brand
    from .live import wa_number
    from .monthly_report import mark_shared, message, report
    from .tutor_pay import Rules, month_name
    db = get_db()
    tid = report_access(db, row_id)
    month = report_month(request.form.get("month"))
    rep = report(db, Rules.from_db(db, g.rate["idr_per_ntd"]), row_id, month, tid)
    if rep is None:
        abort(404)
    lang = rep["person"].get("lang") if rep["person"].get("lang") in LANGS else "id"
    app_url = (brand(db).get("app_url") or "").rstrip("/")
    link = f"{app_url}{url_for('main.monthly_report', row_id=row_id, month=month)}" if app_url else None
    text = message(rep, lang, f"{month_name(month, lang)} {month[:4]}", link)
    log_id = mark_shared(db, g.user, row_id, month)
    flash(t("mreport.shared_done", name=rep["person"]["name"]), f"undo:{log_id}")
    number = wa_number(rep["person"].get("phone"))
    return redirect(f"https://wa.me/{number}?text={quote(text)}" if number else f"https://wa.me/?text={quote(text)}")


@bp.get("/students/reports")
@login_required("admin", "tutor")
def monthly_reports():
    """Students → Monthly reports: every student with reported lessons in the month, open / share / shared on."""
    from .monthly_report import month_list
    from .tutor_pay import Rules, month_name, picker_years
    from .tutor_pay_pages import this_month
    db = get_db()
    month = report_month(request.args.get("month"))
    tid = my_tutor_id(db) if g.user["role"] == "tutor" else None
    rows = month_list(db, Rules.from_db(db, g.rate["idr_per_ntd"]), month, tid)
    only = request.args.get("show") == "unshared"
    n_unshared = sum(1 for r in rows if not r["shared"])
    if only:
        rows = [r for r in rows if not r["shared"]]
    return render_template("monthly_reports.html", rows=rows, month=month, only=only, n_unshared=n_unshared,
                           label=f"{month_name(month, g.lang)} {month[:4]}", now=this_month(),
                           years=picker_years({}, month, this_month()),
                           link=lambda m: url_for("main.monthly_reports", month=m, show="unshared" if only else None))


@bp.get("/my-reports")
@login_required("student")
def my_reports():
    """The student's own monthly reports, newest first."""
    from .monthly_report import last_shared, months_of
    from .tutor_pay import month_name
    db = get_db()
    months = [{"month": m, "label": f"{month_name(m, g.lang)} {m[:4]}", "shared": last_shared(db, g.user["id"], m)}
              for m in months_of(db, g.user["id"])]
    return render_template("my_reports.html", months=months)


# ---------------------------------------------------------------- learning (milestone 10)

@bp.get("/courses/<int:course_id>/learning")
@login_required()
def learning(course_id):
    """One student course's Learning page: Syllabus (units in order, progress), Materials (links), Tasks."""
    from . import learning as lr
    db = get_db()
    mode = lr.access(db, g.user, course_id)
    if not mode:
        abort(403 if db.value("SELECT id FROM students WHERE id = ?", course_id) else 404)
    tab = request.args.get("tab") if request.args.get("tab") in ("syllabus", "materials", "tasks") else "syllabus"
    course = lr.course_row(db, course_id)
    course["subject_used"] = lr.subject_of(db, course)
    today = sched.today_in(g.tz)
    ks = lr.tasks(db, course_id, today)
    return render_template("learning.html", course=course, mode=mode, tab=tab, units=lr.units(db, course_id),
                           prog=lr.progress(db, course_id), materials=lr.materials(db, course_id), tasks=ks,
                           average=lr.average(ks), copy_choices=lr.copy_choices(db, g.user, course_id)
                           if mode == "edit" else [])


@bp.post("/units/<int:row_id>/move/<way>")
@login_required("admin", "tutor")
def unit_move(row_id, way):
    from . import learning as lr
    db = get_db()
    cid = db.value("SELECT course_id FROM syllabus_units WHERE id = ?", row_id)
    if way not in ("up", "down") or not cid:
        abort(404)
    if lr.access(db, g.user, cid) != "edit":
        abort(403)
    lr.move(db, row_id, way)
    return redirect(url_for("main.learning", course_id=cid, tab="syllabus", _anchor=f"unit-{row_id}"))


@bp.post("/courses/<int:course_id>/learning/copy")
@login_required("admin", "tutor")
def learning_copy(course_id):
    """Copy another student course's syllabus and materials here (separate afterwards); Undo removes the copies."""
    from . import learning as lr
    db = get_db()
    source = request.form.get("source", "")
    if lr.access(db, g.user, course_id) != "edit" or not source.isdigit() or \
            lr.access(db, g.user, int(source)) != "edit":
        abort(403)
    log_id = lr.copy_from(db, g.user, int(source), course_id)
    src = lr.course_row(db, int(source))
    flash(t("learning.copied", name=src["student_name"]), f"undo:{log_id}")
    return redirect(url_for("main.learning", course_id=course_id, tab="syllabus"))


@bp.get("/tasks/to-score")
@login_required("admin", "tutor")
def tasks_to_score():
    """Tasks handed in and not scored yet (a tutor: their own courses), oldest first: the tutor's Home opens it."""
    db = get_db()
    tid = my_tutor_id(db) if g.user["role"] == "tutor" else None
    mine = " AND s.tutor_id = ?" if tid else ""
    rows = db.all("SELECT k.*, u.name AS student_name, s.subject, s.class_type FROM tasks k "
                  "JOIN students s ON s.id = k.course_id JOIN users u ON u.id = s.user_id "
                  f"WHERE COALESCE(k.removed, 0) = 0 AND k.done_at IS NOT NULL AND k.score IS NULL{mine} "
                  "ORDER BY k.done_at", *([tid] if tid else []))
    return render_template("tasks_to_score.html", rows=rows)


@bp.get("/my-learning")
@login_required("student")
def my_learning():
    """The student's courses with their syllabus progress, materials and tasks to do."""
    from . import learning as lr
    db = get_db()
    today = sched.today_in(g.tz)
    courses = []
    for c in db.all("SELECT s.id FROM students s WHERE s.user_id = ? AND s.status != 'stopped' ORDER BY s.id",
                    g.user["id"]):
        row = lr.course_row(db, c["id"])
        row["subject_used"] = lr.subject_of(db, row)
        ks = lr.tasks(db, c["id"], today)
        courses.append({**row, "prog": lr.progress(db, c["id"]), "n_materials": len(lr.materials(db, c["id"])),
                        "open": [k for k in ks if k["state"] in ("to_do", "late")], "average": lr.average(ks)})
    return render_template("my_learning.html", courses=courses)


def sched_day(les: dict) -> str:
    from .money import nice_date
    return nice_date(sched.local(les["start_utc"], les["tz"] or "+7").date().isoformat())


@bp.post("/lessons/<int:row_id>/reply")
@login_required("student")
def lesson_reply(row_id):
    db = get_db()
    answer = request.form.get("answer")
    les = db.one("SELECT * FROM lessons WHERE id = ? AND student_id IN (SELECT id FROM students WHERE user_id = ?)",
                 row_id, g.user["id"])
    if not les or answer not in ("confirmed", "declined"):
        abort(404)
    if les["status"] != "scheduled" or les["start_utc"] < sched.utc_now():
        flash(t("reply.too_late"), "error")
    else:
        sched.reply(db, row_id, answer)
        db.insert("change_log", {"at": sched.now_utc(), "user_id": g.user["id"], "who": g.user["name"],
                                 "entity": "lesson", "row_id": row_id, "action": answer})
        db.commit()
        flash(t(f"reply.{answer}"), "success")
    back = request.form.get("back", "")
    return redirect(back if back.startswith("/") and not back.startswith("//") else url_for("main.my_lessons"))


@bp.get("/my-lessons")
@login_required("student")
def my_lessons():
    db = get_db()
    sched.keep_ahead(db, g.tz)
    where, args = lesson_scope(db)
    now = sched.utc_now()
    coming = shown(sched.lessons(db, f"{where} AND l.start_utc >= ?", *args, now))
    past = shown(sched.lessons(db, f"{where} AND l.start_utc < ? AND l.attendance IS NOT NULL", *args, now,
                               order="l.start_utc DESC"))[:20]
    return render_template("my_lessons.html", coming=coming, past=past)


# ---------------------------------------------------------------- course rates, settings

@bp.get("/rates")
@login_required("admin")
def rates():
    db = get_db()
    rows = db.all("SELECT * FROM course_rates ORDER BY subject, class_type")
    default_admin = int(db.setting("admin_fee_default", DEFAULT_ADMIN_FEE))
    for r in rows:
        admin = r["admin_fee"] if r["admin_fee"] is not None else default_admin
        r["tutor_fee"] = None if r["price"] is None else r["price"] - admin
        r["admin_used"] = admin
    return render_template("rates.html", rates=rows)


@bp.get("/settings/accounts")
@login_required("admin")
def accounts():
    """The payment accounts are part 3 of the Settings page (one place for every setting)."""
    return redirect(url_for("main.settings", _anchor="accounts"))


@bp.post("/settings/accounts/<int:row_id>/<action>")
@login_required("admin")
def account_active(row_id, action):
    """Remove (archive) or restore an account: logged like every change, so the message offers Undo."""
    if action not in ("remove", "restore"):
        abort(404)
    db = get_db()
    ent = ENTITIES["account"]
    before = ent.load(db, row_id) or abort(404)
    db.update("payment_accounts", row_id, {"active": 0 if action == "remove" else 1})
    log_id = db.insert("change_log", {"at": sched.now_utc(), "user_id": g.user["id"], "who": g.user["name"],
                                      "entity": "account_state", "row_id": row_id, "action": action,
                                      "before": json.dumps({"active": 1 if action == "remove" else 0}),
                                      "after": json.dumps({"active": 0 if action == "remove" else 1})})
    db.commit()
    flash(t(f"accounts.{action}d", name=before["name"]), f"undo:{log_id}")
    return redirect(url_for("main.settings", _anchor="accounts"))


@bp.post("/remove/<entity>/<int:row_id>")
@login_required("admin", "tutor")
def remove_record(entity, row_id):
    """Remove one expense, expense category or teaching hours (hidden, not deleted): the message offers Undo."""
    from .edit import remove
    db = get_db()
    ent = ENTITIES.get(entity)
    if not hasattr(ent, "REMOVE_TABLE"):
        abort(404)
    if not allowed(ent, db, g.user, row_id):
        abort(403)
    before = ent.load(db, row_id) or abort(404)
    log_id = remove(db, g.user, ent, row_id)
    flash(t("edit.removed", what=ent.title(before)), f"undo:{log_id}")
    return redirect(ent.back(db, row_id, before))


@bp.get("/schedule/free")
@login_required("admin", "tutor")
def free_slots():
    """Free slots and the weekly load (milestone 8): one card per tutor (a tutor: only their own), a week picker and,
    for the admin tutor, a subject filter (to place a new student)."""
    from datetime import date, timedelta
    from .free_slots import healthy_hours, tutor_week
    db = get_db()
    sched.keep_ahead(db, g.tz)
    try:
        picked = date.fromisoformat(request.args.get("week", ""))
    except ValueError:
        picked = sched.today_in(g.tz)
    monday = sched.week_start(picked)
    subject = request.args.get("subject", "")[:60]
    if g.user["role"] == "admin":
        people = tutors_query(db, "u.active = 1")
        if subject:
            people = [p for p in people if subject in (p["courses"] or [])]
    else:
        people = tutors_query(db, "t.id = ?", my_tutor_id(db))
    healthy = healthy_hours(db)
    cards = [{"tutor": p, **tutor_week(db, p["id"], monday, g.tz, healthy)} for p in people]
    today = sched.today_in(g.tz)
    subjects = sorted({c for p in tutors_query(db, "u.active = 1") for c in (p["courses"] or [])}) \
        if g.user["role"] == "admin" else []
    return render_template("free_slots.html", cards=cards, monday=monday, today=today, healthy=healthy,
                           subject=subject, subjects=subjects,
                           prev=(monday - timedelta(days=7)).isoformat(), next=(monday + timedelta(days=7)).isoformat(),
                           link=lambda m: url_for("main.free_slots", week=f"{m}-01", subject=subject or None),
                           years=list(range(min(today.year, monday.year) - 1, max(today.year, monday.year) + 2)),
                           is_this_week=monday == sched.week_start(today))


@bp.get("/settings")
@login_required("admin")
def settings():
    db = get_db()
    from .accounts import accounts as all_accounts
    from .mail import configured
    from .selfcheck import last
    from .slip_layout import load as slip_layout
    from .expenses import categories
    rows = all_accounts(db, active_only=False)
    return render_template("settings.html", s=ENTITIES["settings"].load(db), ps=ENTITIES["pay_settings"].load(db),
                           categories=categories(db),
                           b=ENTITIES["brand"].load(db), lay=slip_layout(db), check=last(db),
                           mail_ready=configured(), active=[a for a in rows if a["active"]],
                           removed=[a for a in rows if not a["active"]],
                           log=db.all("SELECT * FROM change_log ORDER BY id DESC LIMIT 15"))


# ---------------------------------------------------------------- the brand logo (Settings → Brand)

@bp.get("/brand/logo/<int:image_id>")
def brand_logo(image_id):
    """The logo is public (the sign-in page shows it); its address changes with every new logo, so it is kept long."""
    from .brand import logo_bytes
    found = logo_bytes(get_db(), image_id)
    if not found:
        abort(404)
    resp = Response(found[0], mimetype=found[1])
    resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return resp


@bp.route("/settings/logo", methods=["GET", "POST"])
@login_required("admin")
def logo_page():
    """Change the logo: choose a picture, see it next to the current one (in the browser), save; undo afterwards."""
    from .brand import add_logo, logo_info, set_logo
    db = get_db()
    if request.method == "POST":
        if request.form.get("step") == "cancel":
            return redirect(url_for("main.settings", _anchor="brand"))
        if request.form.get("step") == "remove":
            if logo_info(db):
                log_id = set_logo(db, g.user, None)
                flash(t("brand.logo_removed"), f"undo:{log_id}")
            return redirect(url_for("main.settings", _anchor="brand"))
        f = request.files.get("logo")
        try:
            new_id = add_logo(db, f.read() if f else b"", g.user["name"])
        except ValueError as e:
            db.rollback()
            flash(t(str(e)), "error")
            return redirect(url_for("main.logo_page"))
        log_id = set_logo(db, g.user, new_id)
        flash(t("brand.logo_saved"), f"undo:{log_id}")
        return redirect(url_for("main.settings", _anchor="brand"))
    return render_template("logo.html", current=logo_info(db))


# ---------------------------------------------------------------- the one editing flow for every record

@bp.route("/edit/<entity>/new", methods=["GET", "POST"], defaults={"row_id": None})
@bp.route("/edit/<entity>/<int:row_id>", methods=["GET", "POST"])
@login_required()                       # who may change what: each kind of record says so (`allowed`)
def edit(entity, row_id):
    db = get_db()
    ent = ENTITIES.get(entity) or abort(404)
    if entity in ONE_RECORD:                                # one record: always "change", never "new"
        if row_id is None:
            return redirect(url_for("main.edit", entity=entity, row_id=1))
        row_id = 1
    if entity == "report" and row_id is None:
        abort(404)
    if not allowed(ent, db, g.user, row_id):
        abort(403)
    if hasattr(ent, "guard") and request.method == "GET":
        stop = ent.guard(db, row_id, request.args)
        if stop:
            flash(t(stop[1]), "info")
            return redirect(stop[0])
    before = ent.load(db, row_id) if row_id is not None else None
    if row_id is not None and before is None:
        abort(404)
    is_new = before is None
    step = request.form.get("step", "form")
    values, errors = (before or ent.blank(db)), {}
    if entity == "report" and not before.get("attendance"):
        values = {**before, **ent.blank(db)}          # a new report starts with 1 session
    fixed = ent.fixed(is_new) if hasattr(ent, "fixed") else set()
    if request.method == "POST":
        values, errors = read_form(ent, db, request.form)
        if before:                                     # fixed fields of a saved record keep their value (never
            for name in fixed:                         # taken from the form, e.g. a task cannot be moved to a
                if name in before:                     # course its tutor does not teach)
                    values[name] = before[name]
                    errors.pop(name, None)
        if hasattr(ent, "on_post"):
            values = ent.on_post(values, request.form)
        if step == "cancel":
            return redirect(ent.back(db, row_id, values))
        if step == "preview" and not errors:
            return render_template("preview.html", ent=ent, row_id=row_id, values=values, is_new=is_new, db=db,
                                   rows=preview_rows(ent, db, before, values, g.lang),
                                   review=ent.review(db, values, row_id) if hasattr(ent, "review") else None,
                                   values_json=json.dumps(values), before_fp=fingerprint(before or {}),
                                   **(ent.designer(db, values) if hasattr(ent, "designer") else {}))
        if step == "save" and not errors:
            if fingerprint(before or {}) != request.form.get("before_fp"):
                flash(t("edit.changed_meanwhile"), "error")
            else:
                new_id, log_id = save_change(ent, db, g.user, row_id, before, values)
                flash(t("edit.saved", what=ent.title(values)), f"undo:{log_id}")
                if entity == "student" and is_new:              # next: their first course
                    flash(t("student.add_course_next"), "info")
                    return redirect(url_for("main.edit", entity="course", student=new_id))
                return redirect(ent.back(db, new_id, values))
    extra = ent.designer(db, values) if hasattr(ent, "designer") else {}
    return render_template(getattr(ent, "form_template", "form.html"), ent=ent, row_id=row_id, values=values,
                           errors=errors, fields=ent.fields(db), is_new=is_new, db=db, fixed=fixed,
                           review=ent.review(db, values, row_id) if hasattr(ent, "review") else None, **extra)


@bp.post("/undo/<int:log_id>")
@login_required()                       # only one's own last change (edit.undo)
def undo_change(log_id):
    db = get_db()
    row = db.one("SELECT entity, row_id FROM change_log WHERE id = ?", log_id) or {"entity": None, "row_id": None}
    entity = row["entity"]
    error = undo(db, g.user, log_id)
    flash(t(error) if error else t("undo.done"), "error" if error else "success")
    # Back to the list: after undoing a new record, its own page no longer exists.
    if entity == "account_state":
        return redirect(url_for("main.settings", _anchor="accounts"))
    if entity == "logo":
        return redirect(url_for("main.settings", _anchor="brand"))
    if entity == "reminder":
        return redirect(url_for("pay.reminders_page"))
    if entity == "monthly_report":
        return redirect(url_for("main.monthly_reports"))
    if entity == "learning_copy":
        return redirect(url_for("main.learning", course_id=row["row_id"], tab="syllabus"))
    if entity in ("unit", "material", "task", "task_handin", "task_score"):
        table = {"unit": "syllabus_units", "material": "materials"}.get(entity, "tasks")
        cid = db.value(f"SELECT course_id FROM {table} WHERE id = ?", row["row_id"])
        if cid:
            return redirect(url_for("main.learning", course_id=cid,
                                    tab={"unit": "syllabus", "material": "materials"}.get(entity, "tasks")))
    if entity == "payment":
        return redirect(url_for("pay.payments_page"))
    if entity == "onedrive_excel":                  # 0.17: the OneDrive Excel file put back
        return redirect(url_for("data.page", _anchor="onedrive"))
    if entity == "teaching_hours" and g.user["role"] == "tutor":
        return redirect(url_for("main.profile", _anchor="hours"))
    if entity == "expense_category":
        return redirect(url_for("main.settings", _anchor="categories"))
    return redirect(url_for(ENTITIES[entity].list_endpoint) if entity in ENTITIES else url_for("main.home"))


# ---------------------------------------------------------------- profile (own preferences and password)

@bp.route("/profile", methods=["GET", "POST"])
@login_required()
def profile():
    db = get_db()
    if request.method == "POST":
        if request.form.get("form") == "prefs":
            prefs = {"lang": request.form.get("lang"), "currency": request.form.get("currency"),
                     "tz": request.form.get("tz"), "theme": request.form.get("theme")}
            if prefs["lang"] in LANGS and prefs["currency"] in CURRENCIES and prefs["tz"] in ("+7", "+8") \
                    and prefs["theme"] in ("auto", "light", "dark"):
                db.update("users", g.user["id"], prefs)
                db.commit()
                g.lang = prefs["lang"]
                flash(t("profile.saved"), "success")
            return redirect(url_for("main.profile"))
        old, p1, p2 = (request.form.get(k, "") for k in ("old", "password", "password2"))
        if not check_password_hash(g.user["password_hash"] or "", old):
            flash(t("password.old_wrong"), "error")
        elif len(p1) < MIN_PASSWORD:
            flash(t("password.too_short", n=MIN_PASSWORD), "error")
        elif p1 != p2:
            flash(t("password.mismatch"), "error")
        else:
            db.update("users", g.user["id"], {"password_hash": generate_password_hash(p1)})
            db.commit()
            flash(t("password.changed"), "success")
        return redirect(url_for("main.profile"))
    from .free_slots import hours_of
    tid = my_tutor_id(db) if g.user["role"] == "tutor" else None
    return render_template("profile.html", langs=LANGS, hours=hours_of(db, tid) if tid else None, tutor_id=tid)


@bp.get("/lang/<code>")
def set_lang(code):
    if code in LANGS:
        session["lang"] = code
        if g.user:
            get_db().update("users", g.user["id"], {"lang": code})
            get_db().commit()
    back = request.args.get("back", "/")
    return redirect(back if back.startswith("/") and not back.startswith("//") else "/")


# ---------------------------------------------------------------- guide, what's new, version, health

def changelog_entries() -> list[dict]:
    """VERSION_LOG.md -> [{version, date, title, items}], newest first (the file's own order)."""
    entries, cur = [], None
    with open(os.path.join(ROOT, "VERSION_LOG.md"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^## (\S+) · (.+?) · (.+)$", line.strip())
            if m:
                cur = {"version": m[1], "date": m[2], "title": m[3], "items": []}
                entries.append(cur)
            elif cur and line.startswith("- "):
                cur["items"].append(line[2:].strip())
    return entries


@bp.get("/guide")
@login_required()
def guide():
    return render_template(f"guide_{g.lang}.html")


@bp.get("/whats-new")
@login_required()
def whats_new():
    return render_template("whats_new.html", entries=changelog_entries())


@bp.get("/version")
def version():
    return {"version": VERSION, "commit": (os.environ.get("VERCEL_GIT_COMMIT_SHA") or "local")[:7]}
# /health lives in live.py (with the daily self-check)
