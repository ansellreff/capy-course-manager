"""Data page (admin tutor): import from the CapyCourse Excel file, download a backup, restore a backup or a
checkpoint. Every step shows a preview first; a checkpoint is made before anything is written."""
import json
import os
from datetime import date, datetime

from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, send_file, url_for
from itsdangerous import BadSignature, URLSafeSerializer

from .auth import login_required
from .backup import check_backup, checkpoints, counts, make_checkpoint, restore, snapshot
from .change_notes import log_export
from .db import get_db
from .excel_export import export, newest, verify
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
    out = unique_path(folder, f"capycourse_export_{datetime.now():%Y-%m-%d_%H%M%S}" +
                      ("_practice" if practice else ""))           # 0.14: every copy kept: never overwrite one
    db = get_db()
    report = export(db, source, out, practice)
    problems = verify(db, out, source, practice)
    if problems:
        os.remove(out)                              # only the copy just made, known by its exact name
        flash(t("excel.check_failed", n=len(problems)), "error")
        return redirect(url_for("data.page"))
    # 0.14 (owner, 28 Nov 2026): every copy is kept and logged with its change note, until the owner deletes it
    log_export(db, out, excel_dir(), report["note"], g.user["name"], practice)
    return send_file(out, as_attachment=True, download_name=os.path.basename(out))


# ---------------------------------------------------------------- 0.17: the linked Excel file, updated in place

@bp.post("/linked/file")
@login_required("admin")
def linked_file():
    """Which workbook is linked: its path on this PC (in the OneDrive folder). Logged; nothing is written to it."""
    from .db import now_utc
    from .linked_excel import PATH_KEY, LinkedError, check_path
    db = get_db()
    try:
        p = check_path(request.form.get("path", ""))
    except LinkedError as e:
        flash(t(str(e)), "error")
        return redirect(url_for("data.page", _anchor="linked"))
    before = db.setting(PATH_KEY)
    db.set_setting(PATH_KEY, p)
    # only the file names in the change log: the full path (this PC's folders) stays out of backups
    db.insert("change_log", {"at": now_utc(), "user_id": g.user["id"], "who": g.user["name"],
                             "entity": "linked_excel", "action": "linked",
                             "before": os.path.basename(before) if before else None, "after": os.path.basename(p)})
    db.commit()
    flash(t("linked.file_set", name=os.path.basename(p)), "success")
    return redirect(url_for("data.page", _anchor="linked"))


@bp.post("/linked/preview")
@login_required("admin")
def linked_preview():
    """Step 1: the update made and checked on a copy; the page shows what changes. The file is not written yet."""
    from .linked_excel import LinkedError, path, prepare
    db = get_db()
    p = path(db)
    try:
        prep = prepare(db, p, excel_dir())
    except LinkedError as e:
        flash(t(str(e)), "error")
        return redirect(url_for("data.page", _anchor="linked"))
    payload = _signer("linked").dumps({"token": prep["token"], "stamp": prep["stamp"], "path": p})
    return render_template("linked_preview.html", prep=prep, name=os.path.basename(p), payload=payload,
                           **note_helpers())


@bp.post("/linked/save")
@login_required("admin")
def linked_save():
    """Step 2: write the checked copy into the linked file (only if it did not change since the preview)."""
    from .linked_excel import LinkedError, discard, path, save
    db = get_db()
    try:
        data = _signer("linked").loads(request.form.get("payload", ""))
    except BadSignature:
        flash(t("import.expired"), "error")
        return redirect(url_for("data.page", _anchor="linked"))
    if request.form.get("step") == "cancel":
        discard(excel_dir(), data.get("token"))
        return redirect(url_for("data.page", _anchor="linked"))
    if data.get("path") != path(db):                         # another file was linked meanwhile
        discard(excel_dir(), data.get("token"))
        flash(t("linked.e_changed"), "error")
        return redirect(url_for("data.page", _anchor="linked"))
    try:
        log_id = save(db, data["path"], excel_dir(), data["token"], data["stamp"], g.user)
    except LinkedError as e:
        flash(t(str(e)), "error")
        return redirect(url_for("data.page", _anchor="linked"))
    flash(t("linked.updated", name=os.path.basename(data["path"])), f"undo:{log_id}")
    return redirect(url_for("data.page", _anchor="linked"))


# ---------------------------------------------------------------- 0.14: the export log and the import log

def note_helpers() -> dict:
    from .change_notes import F, SETTING_WORDS, grouped, show
    return {"grouped": grouped, "show": show, "field_word": lambda f: F.get(f, SETTING_WORDS.get(f, f))}


def _inside(rel: str | None) -> str | None:
    """The full path of a logged file, only when it is inside the excel folder."""
    if not rel:
        return None
    base = os.path.realpath(excel_dir())
    path = os.path.realpath(os.path.join(base, rel))
    return path if path.startswith(base + os.sep) else None


def _entry(table: str, row_id: int):
    from flask import abort
    row = get_db().one(f"SELECT * FROM {table} WHERE id = ?", row_id)
    if not row:
        abort(404)
    row["path"] = _inside(row["file"])
    row["exists"] = bool(row["path"]) and os.path.exists(row["path"])
    row["entries"] = json.loads(row["note"]) if row.get("note") else None
    return row


@bp.get("/exports/<int:row_id>")
@login_required("admin")
def export_note_page(row_id):
    e = _entry("export_log", row_id)
    return render_template("note_view.html", kind="export", e=e, **note_helpers())


@bp.get("/imports/<int:row_id>")
@login_required("admin")
def import_note_page(row_id):
    e = _entry("import_log", row_id)
    return render_template("note_view.html", kind="import", e=e, **note_helpers())


@bp.get("/<any(exports, imports):kind>/<int:row_id>/download")
@login_required("admin")
def log_download(kind, row_id):
    e = _entry("export_log" if kind == "exports" else "import_log", row_id)
    if not e["exists"]:
        flash(t("log.file_missing"), "error")
        return redirect(url_for("data.page"))
    return send_file(e["path"], as_attachment=True, download_name=os.path.basename(e["path"]))


@bp.post("/<any(exports, imports):kind>/<int:row_id>/delete")
@login_required("admin")
def log_delete(kind, row_id):
    """Delete one logged file and its entry (owner: "I can modify the log by deleting the file I don't need").
    First a confirm page with the file and its note; nothing is deleted without confirm=yes. One file at a time."""
    from .db import now_utc
    table = "export_log" if kind == "exports" else "import_log"
    e = _entry(table, row_id)
    db = get_db()
    is_base = kind == "imports" and e["path"] and newest(source_dir()) and \
        os.path.realpath(newest(source_dir())) == e["path"]
    if request.form.get("confirm") != "yes":
        return render_template("log_delete.html", kind=kind, e=e, is_base=is_base, **note_helpers())
    if e["exists"]:
        try:
            os.remove(e["path"])
        except PermissionError:
            flash(t("log.file_open"), "error")
            return redirect(url_for("data.page"))
    db.run(f"DELETE FROM {table} WHERE id = ?", row_id)
    db.insert("change_log", {"at": now_utc(), "user_id": g.user["id"], "who": g.user["name"],
                             "entity": "export_file" if kind == "exports" else "import_file", "row_id": row_id,
                             "action": "deleted", "before": e["file"]})
    db.commit()
    flash(t("log.file_deleted", name=os.path.basename(e["file"])), "success")
    return redirect(url_for("data.page", _anchor="export-log" if kind == "exports" else "import-log"))


def unique_path(folder: str, stem: str, ext: str = ".xlsx") -> str:
    """folder/stem.xlsx, or stem_2.xlsx, stem_3.xlsx … when a file with that name is already there."""
    path, n = os.path.join(folder, stem + ext), 2
    while os.path.exists(path):
        path, n = os.path.join(folder, f"{stem}_{n}{ext}"), n + 1
    return path


def _signer(kind: str) -> URLSafeSerializer:
    return URLSafeSerializer(current_app.secret_key, salt=f"capy-{kind}")


@bp.get("/")
@login_required("admin")
def page():
    from .practice import practice_counts
    from .change_notes import adopt_files, summary
    db = get_db()
    source = newest(source_dir()) if not os.environ.get("VERCEL") else None
    if not os.environ.get("VERCEL") and os.path.isdir(excel_dir()):
        adopt_files(db, excel_dir())                # copies made before the logs: listed too, so they can be deleted
    exports = db.all("SELECT id, made_at, made_by, file, practice, size, note, previous_id FROM export_log "
                     "ORDER BY COALESCE(made_at, '') DESC, id DESC")
    imports = db.all("SELECT id, at, who, file, note, counts FROM import_log ORDER BY COALESCE(at, '') DESC, id DESC")
    for row in exports + imports:
        path = _inside(row["file"])
        row["exists"] = bool(path) and os.path.exists(path)
        row["n"] = summary(json.loads(row["note"])) if row.get("note") else None
        row["is_base"] = bool(source) and bool(path) and os.path.realpath(source) == path
    from .linked_excel import info
    linked = info(db) if not os.environ.get("VERCEL") else None
    return render_template("data.html", checkpoints=checkpoints(db), practice=practice_counts(db),
                           source=os.path.basename(source) if source else None, exports=exports, imports=imports,
                           linked=linked)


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
    data["_file"] = None
    if not os.environ.get("VERCEL"):            # on this PC: keep it as the newest source for the updated copy
        os.makedirs(source_dir(), exist_ok=True)
        f.stream.seek(0)
        path = unique_path(source_dir(), f"capycourse_source_{datetime.now():%Y-%m-%d_%H%M%S}")   # 0.14: every import kept
        name = os.path.basename(path)
        f.save(path)
        data["_file"] = f"source/{name}"
    from .change_notes import import_note
    entries = import_note(get_db(), data)       # 0.14: what this import would change, item by item
    return render_template("import_preview.html", p=plan(get_db(), data), data=data, entries=entries,
                           payload=_signer("import").dumps(data), **note_helpers())


@bp.post("/import/save")
@login_required("admin")
def import_save():
    try:
        data = _signer("import").loads(request.form.get("payload", ""))
    except BadSignature:
        flash(t("import.expired"), "error")
        return redirect(url_for("data.page"))
    db = get_db()
    from .change_notes import import_note, log_import
    entries = import_note(db, data)             # before anything is written: the app now vs the Excel
    make_checkpoint(db, t("checkpoint.before_import"))
    n = apply(db, data, g.user)
    iid = log_import(db, g.user, data.get("_file"), entries, {k: v for k, v in n.items() if isinstance(v, (int, float))})
    flash(t("import.done", tutors=n["tutors"], students=n["students"], courses=n["courses"], rates=n["rates"]),
          "success")
    if n.get("pay_rows") or n.get("salary"):
        flash(t("import.done_pay", rows=n["pay_rows"], salary=n["salary"]), "success")
    if n.get("expenses") or n.get("hours"):
        flash(t("import.done_school", expenses=n["expenses"], hours=n["hours"]), "success")
    return redirect(url_for("data.import_note_page", row_id=iid))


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
