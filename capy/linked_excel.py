"""The linked Excel file (0.17, owner 30 Nov / 1 Dec 2026): the app updates ONE workbook in place, the owner's
"Capy Course Management Excel.xlsx" in the OneDrive folder synced on this PC, instead of making a new copy each time.
OneDrive uploads the change by itself and keeps the same file, link and version history.

The update is the same tested export as the Data page copy (capy/excel_export.py export() + verify()), with the
linked file as its source:
1. preview: the file is copied to a work folder (excel/linked/, private), the update is made on that copy and checked;
   nothing is written to the linked file yet. The page shows what changes (the export note) and warns when the file
   holds edits typed in Excel that the app does not have yet (the import note: import them first if needed).
2. save: the linked file must be unchanged since the preview (same size and time), else it stops; the current file
   is kept as a backup (excel/linked/backups/, for Undo), then the checked copy replaces the file's contents.
   Excel open on this PC (file locked) stops it with a clear message.
3. undo: puts the backup back, only while the file is still the one the app wrote.
Practice data never goes in (practice=False). Nothing here talks to the internet."""
import hashlib
import json
import os
import shutil
from datetime import datetime

from .db import now_utc

PATH_KEY = "linked_excel_path"          # the full path of the linked workbook on this PC
DEFAULT_NAME = "Capy Course Management Excel.xlsx"
KEEP_UPDATES = 20                        # backups of the newest updates kept; older ones removed after a save


class LinkedError(Exception):
    """str(e) is a text key (capy/i18n)."""


def onedrive_root() -> str | None:
    """The OneDrive folder synced on this PC (Windows sets OneDriveConsumer / OneDrive)."""
    for key in ("OneDriveConsumer", "OneDrive", "OneDriveCommercial"):
        p = os.environ.get(key)
        if p and os.path.isdir(p):
            return p
    return None


def find_default() -> str | None:
    """Where the owner's file is when nothing is set yet: OneDrive → … → Capy Course Management Excel.xlsx."""
    root = onedrive_root()
    if not root:
        return None
    for here, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if DEFAULT_NAME in files:
            return os.path.join(here, DEFAULT_NAME)
    return None


def path(db) -> str | None:
    return db.setting(PATH_KEY) or None


def check_path(p: str) -> str:
    """A usable path: an existing .xlsx file. Returns it cleaned (quotes and spaces around it removed)."""
    p = os.path.abspath(os.path.expandvars(os.path.expanduser((p or "").strip().strip('"'))))
    if not p.lower().endswith(".xlsx"):
        raise LinkedError("linked.e_not_xlsx")
    if not os.path.isfile(p):
        raise LinkedError("linked.e_missing")
    return p


def stamp(p: str) -> dict:
    st = os.stat(p)
    return {"size": st.st_size, "mtime": int(st.st_mtime)}


def _sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def work_dir(base_dir: str) -> str:
    d = os.path.join(base_dir, "linked")
    os.makedirs(os.path.join(d, "backups"), exist_ok=True)
    return d


def info(db) -> dict:
    """For the Data page."""
    p = path(db)
    out = {"path": p, "name": os.path.basename(p) if p else None, "folder": os.path.dirname(p) if p else None,
           "exists": bool(p) and os.path.isfile(p), "found": None, "last": None}
    if not p:
        out["found"] = find_default()
    if out["exists"]:
        out.update(stamp(p))
    row = db.one("SELECT at, who FROM change_log WHERE entity = 'linked_excel' AND action = 'updated' "
                 "AND undone = 0 ORDER BY id DESC LIMIT 1")
    out["last"] = row
    return out


def _remove(f: str):
    try:
        os.remove(f)
    except OSError:
        pass


def _replace_contents(new: str, target: str):
    """Write `new` over `target` (same name and place: OneDrive keeps its link, sharing and version history).
    Written to a temporary file next to it first, then swapped in one step, so a half-written file never shows."""
    tmp = target + ".capy-tmp"
    shutil.copyfile(new, tmp)
    try:
        os.replace(tmp, target)
    finally:
        _remove(tmp)


def _trim_backups(folder: str):
    files = sorted((os.path.join(folder, n) for n in os.listdir(folder)), key=os.path.getmtime)
    for f in files[:-KEEP_UPDATES * 2]:          # each update keeps two files: before, and written
        _remove(f)


# ---------------------------------------------------------------- preview, save, undo

def prepare(db, p: str, base_dir: str) -> dict:
    """Step 1 (preview): the update made and checked on a copy; the linked file is not written.
    Returns what the page shows and the token to save it."""
    from .change_notes import import_note
    from .excel_export import export, verify
    from .importer import read_workbook
    if not p or not os.path.isfile(p):
        raise LinkedError("linked.e_missing")
    wd = work_dir(base_dir)
    token = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    source = os.path.join(wd, f"before_{token}.xlsx")
    out = os.path.join(wd, f"after_{token}.xlsx")
    before = stamp(p)
    try:
        shutil.copyfile(p, source)
    except PermissionError:
        raise LinkedError("linked.e_locked")
    if stamp(p) != before:                       # OneDrive was writing it just now: try again in a moment
        _remove(source)
        raise LinkedError("linked.e_changed")
    # edits typed in the Excel that the app does not have yet: the update writes the app's values over them
    try:
        data = read_workbook(source)
        excel_edits = [] if data.get("error") else import_note(db, data)
    except Exception:
        excel_edits = []
    try:
        report = export(db, source, out, practice=False)
        problems = verify(db, out, source, practice=False)
    finally:
        db.rollback()                            # the export only reads; never keep a half state
    if problems:
        _remove(source)
        _remove(out)
        raise LinkedError("linked.e_check_failed")
    counts = {k: v for k, v in report.items() if isinstance(v, int) and not isinstance(v, bool) and v}
    note = report["note"]
    return {"token": token, "stamp": before, "counts": counts, "warnings": report["warnings"],
            "entries": note["entries"], "excel_edits": excel_edits,
            "previous_id": (note["previous"] or {}).get("id")}


def save(db, p: str, base_dir: str, token: str, expected: dict, user: dict) -> int:
    """Step 2: write the checked copy into the linked file. Returns the change_log id (for Undo)."""
    from .change_notes import export_note, log_export
    wd = work_dir(base_dir)
    source = os.path.join(wd, f"before_{token}.xlsx")
    out = os.path.join(wd, f"after_{token}.xlsx")
    if not (token and os.path.isfile(source) and os.path.isfile(out)):
        raise LinkedError("linked.e_expired")
    if not p or not os.path.isfile(p):
        raise LinkedError("linked.e_missing")
    if stamp(p) != expected:                     # changed since the preview (Excel, OneDrive, someone else)
        raise LinkedError("linked.e_changed")
    backups = os.path.join(wd, "backups")
    kept_before = os.path.join(backups, f"{token}_before.xlsx")
    kept_written = os.path.join(backups, f"{token}_written.xlsx")
    shutil.copyfile(source, kept_before)         # the file as it was, for Undo
    shutil.copyfile(out, kept_written)
    try:
        _replace_contents(out, p)
    except PermissionError:
        _remove(kept_before)
        _remove(kept_written)
        raise LinkedError("linked.e_locked")
    written = {**stamp(p), "sha": _sha(p)}
    # the export log keeps this update with its change note, like every copy (Data → Export log)
    eid = log_export(db, kept_written, base_dir, export_note(db), user["name"])
    log_id = db.insert("change_log", {
        "at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "linked_excel", "row_id": eid,
        "action": "updated", "before": json.dumps({"backup": os.path.basename(kept_before)}),
        "after": json.dumps({"file": os.path.basename(p), "written": written})})
    db.commit()
    _remove(source)
    _remove(out)
    _trim_backups(backups)
    return log_id


def discard(base_dir: str, token: str):
    """Cancel after a preview: the work copies go; the linked file was never touched."""
    if token and token.replace("_", "").isdigit():
        wd = work_dir(base_dir)
        _remove(os.path.join(wd, f"before_{token}.xlsx"))
        _remove(os.path.join(wd, f"after_{token}.xlsx"))


def undo(db, change: dict, base_dir: str) -> str | None:
    """Put the file back as it was before that update, only while it is still exactly what the app wrote.
    Returns an error key, or None when done."""
    p = path(db)
    before = json.loads(change.get("before") or "{}")
    after = json.loads(change.get("after") or "{}")
    backup = os.path.join(work_dir(base_dir), "backups", before.get("backup") or "-")
    if not p or not os.path.isfile(p) or not os.path.isfile(backup):
        return "linked.e_undo_missing"
    if _sha(p) != (after.get("written") or {}).get("sha"):
        return "undo.changed_since"
    try:
        _replace_contents(backup, p)
    except PermissionError:
        return "linked.e_locked"
    return None

