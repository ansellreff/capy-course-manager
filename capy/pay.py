"""Pages for paying before the lesson: the student's Pay page and the admin tutor's Payments page (capy/payments.py)."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, send_file, url_for

from . import mail, payments, storage
from .auth import login_required
from .db import get_db
from .i18n import t
from .money import fmt
from .views import shown

bp = Blueprint("pay", __name__)


def accounts(db) -> list[str]:
    from .accounts import names
    return names(db)


def notify_admin(db, person: dict, payment: dict, n_lessons: int):
    from .edit import PaySettings
    to = PaySettings().load(db)["notify_email"]          # the e-mail shown in Settings (one source)
    if not to:
        return False
    amount = fmt(payment["amount"], payment["currency"]) if payment["amount"] is not None else "?"
    subject = f"Capy Course: new payment proof from {person['name']} ({amount})"
    body = (f"{person['name']} sent a payment proof for {n_lessons} lesson(s), {amount}.\n\n"
            f"Check it: {url_for('pay.payments_page', _external=True)}\n\n"
            "This e-mail is sent by Capy Course Manager.")
    return mail.send(to, subject, body)


@bp.route("/pay", methods=["GET", "POST"])
@login_required("student")
def pay():
    db = get_db()
    if request.method == "POST":
        ids = [int(x) for x in request.form.getlist("lesson") if x.isdigit()]
        f = request.files.get("proof")
        if not ids:
            flash(t("pay.choose_lessons"), "error")
            return redirect(url_for("pay.pay"))
        if not f or not f.filename:
            flash(t("pay.need_proof"), "error")
            return redirect(url_for("pay.pay"))
        try:
            name, kind = storage.save(f.read(storage.MAX_BYTES + 1))
        except ValueError as exc:
            flash(t(f"pay.file_{exc}"), "error")
            return redirect(url_for("pay.pay"))
        try:
            pid = payments.submit(db, g.user, ids, name, kind, request.form.get("note", ""), g.rate["idr_per_ntd"],
                                  g.tz)
        except ValueError:
            flash(t("pay.lessons_changed"), "error")
            return redirect(url_for("pay.pay"))
        p = db.one("SELECT * FROM payments WHERE id = ?", pid)
        notify_admin(db, g.user, p, len(ids))
        flash(t("pay.sent"), "success")
        return redirect(url_for("pay.pay"))
    lessons = shown(payments.amounts(db, payments.payable(db, g.user["id"], g.tz), g.rate["idr_per_ntd"]))
    history = db.all("SELECT * FROM payments WHERE user_id = ? ORDER BY id DESC LIMIT 30", g.user["id"])
    for p in history:
        p["lessons"] = shown(payments.lessons_of(db, p["id"]))
    from .accounts import for_students
    return render_template("pay.html", lessons=lessons, history=history, info=db.setting("payment_info"),
                           accounts=[a for a in for_students(db) if a["account_number"]],
                           overdue_days=my_overdue(db))


def my_overdue(db) -> int | None:
    """The signed-in student's days overdue under the payment rule (warn / pause), else None."""
    from .reminders import overdue
    from .schedule import today_in
    from .tutor_pay import Rules
    if "overdue" not in g:
        g.overdue = overdue(db, Rules.from_db(db, g.rate["idr_per_ntd"]), today_in(g.tz))
    return g.overdue.get(g.user["id"]) if g.user["role"] == "student" else None


@bp.get("/payments/reminders")
@login_required("admin")
def reminders_page():
    """Today's payment reminders, one card per student, ready to send with WhatsApp (milestone 7)."""
    from urllib.parse import quote
    from .brand import brand
    from .i18n import LANGS
    from .live import wa_number
    from .reminders import due, history, message, settings
    from .schedule import today_in
    from .tutor_pay import Rules
    db = get_db()
    rate = g.rate["idr_per_ntd"]
    cards, not_due = due(db, Rules.from_db(db, rate), today_in(g.tz), rate)
    b = brand(db)
    url = b.get("app_url") or None
    for c in cards + not_due:
        person = db.one("SELECT phone, lang FROM users WHERE id = ?", c["person_id"]) or {}
        lang = person.get("lang") if person.get("lang") in LANGS else "id"
        c["text"] = message(c, lang, b["school_name"], url)
        number = wa_number(person.get("phone"))
        c["wa"] = f"https://wa.me/{number}?text={quote(c['text'])}" if number else \
            f"https://wa.me/?text={quote(c['text'])}"
        c["pairs"] = ",".join(f"{i['key']}:{i['stage']}" for i in c["items"])
        c["total"] = sum(i["amount"] or 0 for i in c["items"] if i["currency"] == "IDR")
    counts = {s: db.value("SELECT COUNT(*) FROM payments WHERE status = ?", s)
              for s in ("pending", "confirmed", "rejected")}
    return render_template("reminders.html", cards=cards, not_due=not_due, history=history(db), counts=counts,
                           conf=settings(db))


@bp.post("/payments/reminders/<int:person_id>/sent")
@login_required("admin")
def reminder_sent(person_id):
    from .reminders import mark_sent
    db = get_db()
    pairs = [p for p in (request.form.get("pairs") or "").split(",") if ":" in p][:200]
    name = db.value("SELECT name FROM users WHERE id = ? AND role = 'student'", person_id)
    if not pairs or not name:
        abort(400)
    amount = request.form.get("amount", "")
    log_id = mark_sent(db, g.user, person_id, pairs, int(amount) if amount.isdigit() else None)
    flash(t("reminders.marked", name=name), f"undo:{log_id}")
    return redirect(url_for("pay.reminders_page"))


@bp.get("/payments")
@login_required("admin")
def payments_page():
    db = get_db()
    status = request.args.get("status", "pending")
    if status not in ("pending", "confirmed", "rejected"):
        status = "pending"
    rows = db.all("SELECT p.*, u.name FROM payments p JOIN users u ON u.id = p.user_id WHERE p.status = ? "
                  "ORDER BY p.id " + ("ASC" if status == "pending" else "DESC") + " LIMIT 100", status)
    for p in rows:
        p["lessons"] = shown(payments.amounts(db, payments.lessons_of(db, p["id"]), g.rate["idr_per_ntd"]))
    counts = {s: db.value("SELECT COUNT(*) FROM payments WHERE status = ?", s)
              for s in ("pending", "confirmed", "rejected")}
    return render_template("payments.html", rows=rows, status=status, counts=counts, accounts=accounts(db))


def _act(payment_id, action):
    db = get_db()
    try:
        if action == "confirm":
            into = request.form.get("paid_into") or None
            known = accounts(db)
            if known and into not in known:              # never a silent first choice: the admin picks the account
                flash(t("payments.need_account"), "error")
                return redirect(url_for("pay.payments_page"))
            log_id = payments.confirm(db, g.user, payment_id, into)
        elif action == "reject":
            reason = (request.form.get("reason") or "").strip()
            if not reason:
                flash(t("payments.need_reason"), "error")
                return redirect(url_for("pay.payments_page"))
            log_id = payments.reject(db, g.user, payment_id, reason)
        else:
            log_id = None
            payments.reopen(db, g.user, payment_id)
    except ValueError:
        flash(t("payments.changed_meanwhile"), "error")
        return redirect(url_for("pay.payments_page"))
    name = db.value("SELECT u.name FROM payments p JOIN users u ON u.id = p.user_id WHERE p.id = ?", payment_id)
    # accept / reject: the message offers Undo (a misclick is one tap away from being put right)
    flash(t(f"payments.{action}ed" if action != "reopen" else "payments.reopened", name=name),
          f"undo:{log_id}" if log_id else "success")
    return redirect(url_for("pay.payments_page", status=request.form.get("back_status", "pending")))


@bp.post("/payments/<int:payment_id>/confirm")
@login_required("admin")
def confirm(payment_id):
    return _act(payment_id, "confirm")


@bp.post("/payments/<int:payment_id>/reject")
@login_required("admin")
def reject(payment_id):
    return _act(payment_id, "reject")


@bp.post("/payments/<int:payment_id>/reopen")
@login_required("admin")
def reopen(payment_id):
    return _act(payment_id, "reopen")


@bp.get("/payments/<int:payment_id>/proof")
@login_required("admin", "student")
def proof(payment_id):
    """The proof file: only for the admin tutor and the student who sent it."""
    db = get_db()
    p = db.one("SELECT * FROM payments WHERE id = ?", payment_id)
    if not p or not p["file"]:
        abort(404)
    if g.user["role"] == "student" and p["user_id"] != g.user["id"]:
        abort(403)
    try:
        return send_file(storage.path(p["file"]), mimetype=p["file_type"], max_age=0)
    except (ValueError, FileNotFoundError):
        abort(404)
