"""Data page (admin tutor): import from the CapyCourse Excel file, download a backup, restore a backup or a
checkpoint. Every step shows a preview first; a checkpoint is made before anything is written."""
import json
import os
from datetime import date, datetime

from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, send_file, url_for
from itsdangerous import BadSignature, URLSafeSerializer

from .auth import login_required
from .backup import check_backup, checkpoints, counts, make_checkpoint, restore, snapshot
from .db import get_db
from .excel_export import export, keep_only, newest, verify
from .i18n import t
from .importer import apply, plan, read_workbook

bp = Blueprint("data", __name__, url_prefix="/data")


def excel_dir() -> str:
    return current_app.config.get("EXCEL_DIR") or os.path.join(os.path.dirname(current_app.root_path), "excel")


def source_dir() -> str:
    return os.path.join(excel_dir(), "source")


@bp.post("/excel")
@login_required("admin")
def excel_copy():
    """The updated Excel copy: the app's data written into a copy of the newest source workbook, then checked.
    A copy that fails the check is not handed out."""
    source = newest(source_dir())
    if not source:
        flash(t("excel.no_source"), "error")
        return redirect(url_for("data.page"))
    # 0.10 (owner): a practice copy, with the practice (made-up) data, to try how the Excel works. It has its own
    # folder and name, so the real copy in excel/exports/ is never replaced by it; only its newest stays.
    practice = request.form.get("practice") == "1"
    folder = os.path.join(excel_dir(), "exports", "practice") if practice else os.path.join(excel_dir(), "exports")
    out = os.path.join(folder, f"capycourse_export_{datetime.now():%Y-%m-%d_%H%M%S}" +
                       ("_practice" if practice else "") + ".xlsx")
    db = get_db()
    report = export(db, source, out, practice)
    problems = verify(db, out, source, practice)
    if problems:
        os.remove(out)                              # only the copy just made, known by its exact name
        flash(t("excel.check_failed", n=len(problems)), "error")
        return redirect(url_for("data.page"))
    keep_only(out)                                  # only the final copy stays (owner, 27 Nov 2026)
    return send_file(out, as_attachment=True, download_name=os.path.basename(out))


def _signer(kind: str) -> URLSafeSerializer:
    return URLSafeSerializer(current_app.secret_key, salt=f"capy-{kind}")


@bp.get("/")
@login_required("admin")
def page():
    from .practice import practice_counts
    source = newest(source_dir()) if not os.environ.get("VERCEL") else None
    return render_template("data.html", checkpoints=checkpoints(get_db()), practice=practice_counts(get_db()),
                           source=os.path.basename(source) if source else None)


@bp.post("/practice/remove")
@login_required("admin")
def remove_practice():
    """Remove the practice data: first a confirm page with the counts, then (confirm=yes) a checkpoint and the
    removal of exactly the practice rows."""
    from .practice import practice_counts, remove_practice_data
    db = get_db()
    if request.form.get("confirm") != "yes":
        return render_template("practice_remove.html", n=practice_counts(db))
    make_checkpoint(db, t("checkpoint.before_practice_removed"))
    n = remove_practice_data(db, g.user)
    flash(t("practice.removed", **n), "success")
    return redirect(url_for("data.page"))


@bp.post("/import")
@login_required("admin")
def import_preview():
    f = request.files.get("workbook")
    if not f or not f.filename.lower().endswith((".xlsx", ".xlsm")):
        flash(t("import.need_xlsx"), "error")
        return redirect(url_for("data.page"))
    try:
        data = read_workbook(f.stream)
    except Exception:
        flash(t("import.unreadable"), "error")
        return redirect(url_for("data.page"))
    if data.get("error"):
        flash(t(data["error"]), "error")
        return redirect(url_for("data.page"))
    if not os.environ.get("VERCEL"):            # on this PC: keep it as the newest source for the updated copy
        os.makedirs(source_dir(), exist_ok=True)
        f.stream.seek(0)
        f.save(os.path.join(source_dir(), f"capycourse_source_{date.today().isoformat()}.xlsx"))
    return render_template("import_preview.html", p=plan(get_db(), data), data=data,
                           payload=_signer("import").dumps(data))


@bp.post("/import/save")
@login_required("admin")
def import_save():
    try:
        data = _signer("import").loads(request.form.get("payload", ""))
    except BadSignature:
        flash(t("import.expired"), "error")
        return redirect(url_for("data.page"))
    db = get_db()
    make_checkpoint(db, t("checkpoint.before_import"))
    n = apply(db, data, g.user)
    flash(t("import.done", tutors=n["tutors"], students=n["students"], courses=n["courses"], rates=n["rates"]),
          "success")
    if n.get("pay_rows") or n.get("salary"):
        flash(t("import.done_pay", rows=n["pay_rows"], salary=n["salary"]), "success")
    if n.get("expenses") or n.get("hours"):
        flash(t("import.done_school", expenses=n["expenses"], hours=n["hours"]), "success")
    return redirect(url_for("main.students"))


@bp.get("/backup.json")
@login_required("admin")
def download_backup():
    body = json.dumps(snapshot(get_db()), ensure_ascii=False, indent=1)
    return Response(body, mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=capy-course-backup.json"})


@bp.post("/restore")
@login_required("admin")
def restore_preview():
    db = get_db()
    if request.form.get("checkpoint"):
        row = db.one("SELECT * FROM checkpoints WHERE id = ?", int(request.form["checkpoint"]))
        data = json.loads(row["data"]) if row else None
        source = f"{t('data.checkpoint')} #{row['id']}" if row else ""
    else:
        f = request.files.get("backup")
        try:
            data = json.load(f.stream) if f else None
        except Exception:
            data = None
        source = f.filename if f else ""
    if not check_backup(data):
        flash(t("restore.not_backup"), "error")
        return redirect(url_for("data.page"))
    return render_template("restore_preview.html", source=source, now=counts(snapshot(db)), new=counts(data),
                           taken=data.get("at"), payload=_signer("restore").dumps(data))


@bp.post("/restore/save")
@login_required("admin")
def restore_save():
    try:
        data = _signer("restore").loads(request.form.get("payload", ""))
    except BadSignature:
        flash(t("import.expired"), "error")
        return redirect(url_for("data.page"))
    db = get_db()
    make_checkpoint(db, t("checkpoint.before_restore"))
    restore(db, data, g.user)
    flash(t("restore.done"), "success")
    return redirect(url_for("auth.login"))
