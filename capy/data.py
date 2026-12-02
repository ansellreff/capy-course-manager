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
from .db import get_db, now_utc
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


# ---------------------------------------------------------------- 0.17: the OneDrive Excel file, kept up to date

def _od_fail(e) -> Response:
    flash(t(str(e)), "error")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/signin")
@login_required("admin")
def onedrive_signin():
    """Microsoft's code sign-in: the page shows the code and checks every few seconds until it is approved."""
    from .onedrive import OneDriveError, start_signin
    try:
        start_signin(get_db())
    except OneDriveError as e:
        return _od_fail(e)
    return redirect(url_for("data.onedrive_wait"))


@bp.get("/onedrive/signin")
@login_required("admin")
def onedrive_wait():
    from .onedrive import OneDriveError, poll_signin, waiting
    db = get_db()
    try:
        state = poll_signin(db)
    except OneDriveError as e:
        return _od_fail(e)
    if state == "done":
        db.insert("change_log", {"at": now_utc(), "user_id": g.user["id"], "who": g.user["name"],
                                 "entity": "onedrive", "action": "signed_in"})
        db.commit()
        flash(t("onedrive.signed_in"), "success")
        return redirect(url_for("data.page", _anchor="onedrive"))
    if state != "waiting":
        flash(t(f"onedrive.signin_{state}"), "error")
        return redirect(url_for("data.page", _anchor="onedrive"))
    return render_template("onedrive_signin.html", flow=waiting(db))


@bp.post("/onedrive/folder")
@login_required("admin")
def onedrive_folder():
    """The folder of the link (or one of its subfolders): its Excel files to choose from. Nothing is written."""
    from .onedrive import OneDriveError
    from .onedrive_sync import SyncError, open_folder, open_subfolder
    db = get_db()
    try:
        if request.form.get("folder_id"):
            folder = open_subfolder(db, request.form["drive"], request.form["folder_id"])
        else:
            folder = open_folder(db, request.form.get("link", ""))
    except (OneDriveError, SyncError) as e:
        return _od_fail(e)
    return render_template("onedrive_folder.html", folder=folder)


@bp.post("/onedrive/file")
@login_required("admin")
def onedrive_file():
    from .onedrive import OneDriveError
    from .onedrive_sync import SyncError, choose_file
    try:
        choose_file(get_db(), request.form["drive"], request.form["item"], request.form.get("folder_name", ""), g.user)
    except (OneDriveError, SyncError, KeyError) as e:
        return _od_fail(e if not isinstance(e, KeyError) else "onedrive.e_failed")
    flash(t("onedrive.file_chosen"), "success")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/times")
@login_required("admin")
def onedrive_times():
    """The owner's times: update every … / check every … (minutes, hours, days), each on or off."""
    from .onedrive_sync import SyncError, set_every
    db = get_db()
    try:
        for kind in ("update", "check"):
            set_every(db, kind, request.form.get(f"{kind}_n", ""), request.form.get(f"{kind}_unit", ""),
                      request.form.get(f"{kind}_on") == "1")
    except SyncError as e:
        return _od_fail(e)
    db.insert("change_log", {"at": now_utc(), "user_id": g.user["id"], "who": g.user["name"], "entity": "onedrive",
                             "action": "times", "after": json.dumps({k: request.form.get(k) for k in (
                                 "update_n", "update_unit", "update_on", "check_n", "check_unit", "check_on")})})
    db.commit()
    flash(t("onedrive.times_saved"), "success")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/update")
@login_required("admin")
def onedrive_update():
    """Update now: the same update as the timer, at once (also with no change waiting)."""
    from .onedrive_sync import SyncError, push
    db = get_db()
    try:
        result = push(db, excel_dir(), g.user["name"], g.user["id"], force=True)
    except SyncError as e:
        return _od_fail(e)
    if result == "done":
        log_id = db.value("SELECT MAX(id) FROM change_log WHERE entity = 'onedrive_excel' AND action = 'updated'")
        flash(t("onedrive.updated"), f"undo:{log_id}")
    else:
        flash(t(f"onedrive.push_{result}"), "error" if result != "nothing" else "success")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/check")
@login_required("admin")
def onedrive_check():
    from .onedrive import OneDriveError
    from .onedrive_sync import check
    try:
        result = check(get_db(), excel_dir())
    except OneDriveError as e:
        return _od_fail(e)
    flash(t(f"onedrive.check_{result}"), "success" if result == "ok" else "error")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/import")
@login_required("admin")
def onedrive_import():
    """Import from OneDrive: the file as it is now, with the usual import preview, note and safety copy."""
    from .onedrive import OneDriveError
    from .onedrive_sync import fetch_for_import
    os.makedirs(source_dir(), exist_ok=True)
    path = unique_path(source_dir(), f"capycourse_source_{datetime.now():%Y-%m-%d_%H%M%S}")
    try:
        version = fetch_for_import(get_db(), path)
    except OneDriveError as e:
        return _od_fail(e)
    return _preview_file(path, version)


@bp.post("/onedrive/undo")
@login_required("admin")
def onedrive_undo():
    """Undo last update (also an automatic one): the file as it was before, only while it is still what the app
    wrote."""
    from .onedrive_sync import undo
    db = get_db()
    last = db.one("SELECT * FROM change_log WHERE entity = 'onedrive_excel' AND action = 'updated' AND undone = 0 "
                  "ORDER BY id DESC LIMIT 1")
    if not last:
        flash(t("onedrive.e_undo_missing"), "error")
        return redirect(url_for("data.page", _anchor="onedrive"))
    error = undo(db, last, excel_dir())
    if error:
        flash(t(error), "error")
    else:
        db.run("UPDATE change_log SET undone = 1 WHERE id = ?", last["id"])
        db.commit()
        flash(t("onedrive.undone"), "success")
    return redirect(url_for("data.page", _anchor="onedrive"))


@bp.post("/onedrive/disconnect")
@login_required("admin")
def onedrive_disconnect():
    from .onedrive_sync import disconnect
    disconnect(get_db(), g.user)
    flash(t("onedrive.disconnected"), "success")
    return redirect(url_for("data.page", _anchor="onedrive"))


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
    from .onedrive_sync import config
    onedrive = config(db) if not os.environ.get("VERCEL") else None
    return render_template("data.html", checkpoints=checkpoints(db), practice=practice_counts(db),
                           source=os.path.basename(source) if source else None, exports=exports, imports=imports,
                           onedrive=onedrive)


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
    if os.environ.get("VERCEL"):                # online: read it from the upload, nothing kept
        try:
            data = read_workbook(f.stream)
        except Exception:
            flash(t("import.unreadable"), "error")
            return redirect(url_for("data.page"))
        return _preview(data, None)
    os.makedirs(source_dir(), exist_ok=True)    # on this PC: kept as the newest source for the updated copy
    path = unique_path(source_dir(), f"capycourse_source_{datetime.now():%Y-%m-%d_%H%M%S}")   # 0.14: every import kept
    f.save(path)
    return _preview_file(path)


def _preview_file(path: str, onedrive: dict | None = None):
    """The import preview of a workbook kept in excel/source (chosen file, or 0.17: downloaded from OneDrive)."""
    try:
        data = read_workbook(path)
    except Exception:
        data = {"error": "import.unreadable"}
    if data.get("error"):                       # not a CapyCourse workbook: it does not stay as the newest source
        os.remove(path)                         # only the file just saved, known by its exact name
    return _preview(data, f"source/{os.path.basename(path)}", onedrive)


def _preview(data: dict, file: str | None, onedrive: dict | None = None):
    if data.get("error"):
        flash(t(data["error"]), "error")
        return redirect(url_for("data.page"))
    data["_file"] = file
    data["_onedrive"] = onedrive                # 0.17: the OneDrive version imported (marked known after Import now)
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
    if data.get("_onedrive"):                   # 0.17: that OneDrive version is now in the app: updates go on
        from .onedrive_sync import imported
        imported(db, data["_onedrive"], excel_dir(), _inside(data.get("_file")))   # that file: the known version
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
