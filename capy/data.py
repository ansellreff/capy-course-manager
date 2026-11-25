"""Data page (admin tutor): import from the CapyCourse Excel file, download a backup, restore a backup or a
checkpoint. Every step shows a preview first; a checkpoint is made before anything is written."""
import json

from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, url_for
from itsdangerous import BadSignature, URLSafeSerializer

from .auth import login_required
from .backup import check_backup, checkpoints, counts, make_checkpoint, restore, snapshot
from .db import get_db
from .i18n import t
from .importer import apply, plan, read_workbook

bp = Blueprint("data", __name__, url_prefix="/data")


def _signer(kind: str) -> URLSafeSerializer:
    return URLSafeSerializer(current_app.secret_key, salt=f"capy-{kind}")


@bp.get("/")
@login_required("admin")
def page():
    return render_template("data.html", checkpoints=checkpoints(get_db()))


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
    flash(t("import.done", tutors=n["tutors"], students=n["students"], rates=n["rates"]), "success")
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
