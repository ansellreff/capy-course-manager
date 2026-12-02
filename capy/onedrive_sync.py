"""The OneDrive Excel file kept up to date by itself (0.17 restart, owner 2 Dec 2026; answers in
docs/archive/ONEDRIVE_SYNC_STUDY.md).

- The owner signs in once (onedrive.py), gives the folder link and picks the file ("Capy Course Management
  Excel.xlsx"). The app writes only that file.
- UPDATE (push): every N minutes / hours / days (the owner types it), and only when something changed in the app
  since the last update (the change log), or at once with "Update now":
  1. the file's details: if it was saved by someone else since the version the app knows (the owner, someone with the
     link, Excel online), the updates PAUSE and the Data page and Home ask to import those edits first (owner Q4);
  2. download it, make the usual update on that copy (excel_export.export) and check it (verify): a copy that fails
     its check is never written;
  3. upload it into the same file, only if it is still the version just read (OneDrive refuses otherwise);
  4. keep the before / after copies (excel/onedrive/backups/, newest 20 updates) for Undo, log it in the Export log
     and the change log (OneDrive keeps its own version history too).
  No preview: the owner's exception to "preview before saving" (Q3), with these safety steps instead.
- CHECK: every N minutes / hours / days, or "Check now": has someone saved the file since? Then the updates pause.
- IMPORT FROM ONEDRIVE: the file downloaded into excel/source and the usual import preview; after "Import now" the
  version imported is the one the app knows, and the updates go on.
- Practice data never goes in (practice=False). The timer runs while the app runs on this PC (app.py)."""
import json
import os
import shutil
import threading
import time
from datetime import datetime, timedelta, timezone

from . import onedrive as od
from .db import now_utc

P = "onedrive_"                                   # every setting of this feature: private (never in backups)
UNITS = {"minutes": 60, "hours": 3600, "days": 86400}
DEFAULT_NAME = "Capy Course Management Excel.xlsx"
KEEP_UPDATES = 20
SETTLE_SECONDS = 30                               # changes made close together go out as one update
RETRY_SECONDS = 120                               # the file was open / OneDrive busy: the next try, not every tick
TICK_SECONDS = 15
_lock = threading.Lock()                          # one update / check at a time (timer and buttons)


class SyncError(Exception):
    """str(e) is a text key (capy/i18n)."""


def get(db, key: str, default=None):
    v = db.setting(P + key)
    return default if v in (None, "") else v


def put(db, **values):
    for k, v in values.items():
        db.set_setting(P + k, "" if v is None else (json.dumps(v) if isinstance(v, (dict, list)) else str(v)))
    db.commit()


def config(db) -> dict:
    """Everything the Data page shows."""
    def every(kind, n, unit, on):
        return {"n": int(get(db, f"{kind}_n", n)), "unit": get(db, f"{kind}_unit", unit),
                "on": get(db, f"{kind}_on", on) == "1"}
    out = {"signed_in": od.signed_in(db), "waiting": od.waiting(db), "link": get(db, "link") or "",
           "folder": get(db, "folder_name"), "name": get(db, "name"), "drive": get(db, "drive"), "item": get(db, "item"),
           "update": every("update", 5, "minutes", "1"), "check": every("check", 5, "minutes", "1"),
           "state": get(db, "state", "new"), "detail": get(db, "detail"), "edit_by": get(db, "edit_by"),
           "edit_at": get(db, "edit_at"), "last_push": get(db, "last_push"), "last_check": get(db, "last_check"),
           "last_push_who": get(db, "last_push_who")}
    out["connected"] = bool(out["signed_in"] and out["item"])
    out["pending"] = pending(db) if out["connected"] else 0
    out["next_update"] = next_time(out["last_push"], out["update"]) if out["update"]["on"] else None
    out["next_check"] = next_time(out["last_check"], out["check"]) if out["check"]["on"] else None
    last = db.one("SELECT id, at, who FROM change_log WHERE entity = 'onedrive_excel' AND action = 'updated' "
                  "AND undone = 0 ORDER BY id DESC LIMIT 1")
    out["last_update"] = last
    return out


def seconds(every: dict) -> int:
    return max(60, int(every["n"]) * UNITS.get(every["unit"], 60))


def next_time(last: str | None, every: dict) -> str | None:
    if not last:
        return None
    t = datetime.fromisoformat(last) + timedelta(seconds=seconds(every))
    return t.isoformat(timespec="seconds")


def set_every(db, kind: str, n, unit: str, on: bool):
    """The owner's times (Q2 / Q4): a whole number, minutes / hours / days; at least 1 minute, at most 365 days."""
    try:
        n = int(str(n).strip())
    except ValueError:
        raise SyncError("onedrive.e_every")
    if unit not in UNITS or n < 1 or n * UNITS[unit] > 365 * 86400:
        raise SyncError("onedrive.e_every")
    put(db, **{f"{kind}_n": n, f"{kind}_unit": unit, f"{kind}_on": "1" if on else "0"})


def pending(db) -> int:
    """Changes saved in the app since the last update (the change log; the updates' own entries do not count)."""
    mark = int(get(db, "mark", 0))
    return db.value("SELECT COUNT(*) FROM change_log WHERE id > ? AND entity <> 'onedrive_excel' "
                    "AND entity <> 'onedrive'", mark) or 0


def _state(db, state: str, detail: str | None = None, **more):
    put(db, state=state, detail=detail, **more)


def _work(base_dir: str) -> str:
    d = os.path.join(base_dir, "onedrive")
    os.makedirs(os.path.join(d, "backups"), exist_ok=True)
    return d


def _remove(path: str):
    try:
        os.remove(path)
    except OSError:
        pass


def _trim(folder: str):
    files = sorted((os.path.join(folder, n) for n in os.listdir(folder)), key=os.path.getmtime)
    for f in files[:-KEEP_UPDATES * 2]:            # each update keeps two files: before, and written
        _remove(f)


# ---------------------------------------------------------------- connecting: folder and file

def open_folder(db, link: str) -> dict:
    """The folder of the link and its Excel files / subfolders (nothing is written to OneDrive)."""
    folder = od.folder_of_link(db, link)
    put(db, link=od.check_link(link))
    return {**folder, "items": od.children(db, folder["drive"], folder["id"])}


def open_subfolder(db, drive: str, folder_id: str) -> dict:
    it = od.item(db, drive, folder_id)
    if not it["is_folder"]:
        raise SyncError("onedrive.e_not_folder")
    return {"drive": drive, "id": folder_id, "name": it["name"], "parent": it["parent"],
            "items": od.children(db, drive, folder_id)}


def choose_file(db, drive: str, item_id: str, folder_name: str, user: dict):
    """The one file the app keeps up to date. Its edits are not in the app yet: import first (state "import")."""
    it = od.item(db, drive, item_id)
    if it["is_folder"] or not it["name"].lower().endswith((".xlsx", ".xlsm")):
        raise SyncError("onedrive.e_not_xlsx")
    put(db, drive=drive, item=item_id, name=it["name"], folder_name=folder_name, known_ctag="", known_etag="",
        mark=0, last_push="", last_check=now_utc())
    _state(db, "import", None, edit_by=it["modified_by"], edit_at=it["modified_at"])
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "onedrive",
                             "action": "linked", "after": it["name"]})
    db.commit()


def disconnect(db, user: dict):
    put(db, drive="", item="", name="", folder_name="", known_ctag="", known_etag="", state="new", detail="")
    od.sign_out(db)
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "onedrive",
                             "action": "signed_out"})
    db.commit()


# ---------------------------------------------------------------- check, import, update, undo

TYPED = ("tutors", "students", "rates", "settings", "accounts", "pay_rows", "salary", "year", "hours", "expenses",
         "ntd_account")                           # what people type (the import reads); not the worked-out values


def typed_of(path: str) -> str:
    from .importer import read_workbook
    data = read_workbook(path)
    return json.dumps({k: data.get(k) for k in TYPED}, sort_keys=True, default=str)


def keep_known(base_dir: str, path: str):
    """A copy of the version the app knows (after an import or an update): what a later save is compared with."""
    shutil.copyfile(path, os.path.join(_work(base_dir), "known.xlsx"))


def only_recalculated(db, base_dir: str, it: dict) -> bool:
    """The file was saved since the version the app knows. Did anyone change a TYPED cell? Excel saves by itself
    when the file is only opened (it works out today's date, the exchange rate … again): such a save is no edit
    (found 2 Dec 2026: the owner's file was saved minutes after the import, nothing typed). Then that version becomes
    the known one and the updates go on; a real edit pauses them (owner Q4)."""
    wd = _work(base_dir)
    base = os.path.join(wd, "known.xlsx")
    if not os.path.isfile(base):
        return False
    latest = os.path.join(wd, "latest.xlsx")
    od.download(db, get(db, "drive"), get(db, "item"), latest)
    try:
        same = typed_of(latest) == typed_of(base)
    except Exception:
        same = False
    if same:
        shutil.move(latest, base)
        put(db, known_ctag=it["ctag"], known_etag=it["etag"])
    else:
        _remove(latest)
    return same


def check(db, base_dir: str) -> str:
    """Has someone typed something in the file since the version the app knows? -> "ok" | "edits" (paused)."""
    it = od.item(db, get(db, "drive"), get(db, "item"))
    put(db, last_check=now_utc())
    known = get(db, "known_ctag")
    if not known:
        _state(db, "import", None, edit_by=it["modified_by"], edit_at=it["modified_at"])
        return "edits"
    if it["ctag"] != known and not only_recalculated(db, base_dir, it):
        _state(db, "edits", None, edit_by=it["modified_by"], edit_at=it["modified_at"])
        return "edits"
    if get(db, "state") in ("signin", "offline", "busy", "new", "edits"):
        _state(db, "ok")
    return "ok"


def fetch_for_import(db, dest: str) -> dict:
    """Step 1 of "Import from OneDrive": the file as it is now, into `dest` (excel/source/…). -> its details, kept
    with the preview so the import can mark exactly that version as known."""
    it = od.item(db, get(db, "drive"), get(db, "item"))
    od.download(db, get(db, "drive"), get(db, "item"), dest)
    return {"etag": it["etag"], "ctag": it["ctag"], "by": it["modified_by"], "at": it["modified_at"]}


def imported(db, version: dict, base_dir: str | None = None, path: str | None = None):
    """After "Import now": that version (the file at `path`) is the one the app knows. If the file changed again
    meanwhile, the next check compares again. The import's own changes are in the change log, so the next update
    writes them."""
    put(db, known_ctag=version.get("ctag") or "", known_etag=version.get("etag") or "")
    if base_dir and path and os.path.isfile(path):
        keep_known(base_dir, path)
    _state(db, "ok")


def push(db, base_dir: str, who: str, user_id=None, force: bool = False) -> str:
    """One update. -> "done" | "nothing" (no change since the last update) | "edits" (paused: import first) |
    "busy" (file open / no internet: tried again later) | "failed" (the check failed: nothing written)."""
    from .change_notes import log_export
    from .excel_export import export, verify
    if not _lock.acquire(blocking=False):
        return "busy"
    # also across programs (the app's timer and a script or a second window): a note in the database, at most 10
    # minutes old (found 2 Dec 2026: two updates at the same moment, the second one read the first's save as an edit)
    running = get(db, "running_until")
    if running and datetime.now(timezone.utc) < datetime.fromisoformat(running):
        _lock.release()
        return "busy"
    put(db, running_until=(datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(timespec="seconds"))
    wd = _work(base_dir)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    before = os.path.join(wd, f"before_{stamp}.xlsx")
    after = os.path.join(wd, f"after_{stamp}.xlsx")
    try:
        drive, item_id = get(db, "drive"), get(db, "item")
        if not (drive and item_id):
            raise SyncError("onedrive.e_no_file")
        mark = db.value("SELECT COALESCE(MAX(id), 0) FROM change_log") or 0
        if not force and not pending(db):
            return "nothing"
        known_ctag, known_etag = get(db, "known_ctag"), get(db, "known_etag")
        if not known_ctag:
            _state(db, "import")
            return "edits"
        try:
            it = od.item(db, drive, item_id)
            # saved since the version the app knows: typed edits first (owner Q4); a save by Excel itself (only
            # worked-out values changed) is no edit, and the update goes on
            if it["ctag"] != known_ctag and not only_recalculated(db, base_dir, it):
                _state(db, "edits", None, edit_by=it["modified_by"], edit_at=it["modified_at"])
                return "edits"
            od.download(db, drive, item_id, before)
            try:
                report = export(db, before, after, practice=False)
                problems = verify(db, after, before, practice=False)
            finally:
                db.rollback()                         # the export only reads; never keep a half state
            if problems:
                _remove(before)
                _remove(after)
                _state(db, "failed", problems[0][:300])
                return "failed"
            new = od.upload(db, drive, item_id, after, it["etag"])
        except od.Changed:
            _state(db, "edits")
            return "edits"
        except od.Busy as e:                          # e.g. open for editing somewhere (HTTP 423): try again later
            retry = datetime.now(timezone.utc) + timedelta(seconds=RETRY_SECONDS)
            _state(db, "busy", str(e), retry_at=retry.isoformat(timespec="seconds"))
            return "busy"
        except od.OneDriveError as e:
            _state(db, "signin" if str(e) == "onedrive.e_signin_needed" else "error", str(e))
            return "failed"
        backups = os.path.join(wd, "backups")
        kept_before = os.path.join(backups, f"{stamp}_before.xlsx")
        kept_written = os.path.join(backups, f"{stamp}_written.xlsx")
        shutil.move(before, kept_before)
        shutil.move(after, kept_written)
        eid = log_export(db, kept_written, base_dir, report["note"], who)
        db.insert("change_log", {"at": now_utc(), "user_id": user_id, "who": who, "entity": "onedrive_excel",
                                 "row_id": eid, "action": "updated",
                                 "before": json.dumps({"backup": os.path.basename(kept_before)}),
                                 "after": json.dumps({"etag": new["etag"], "ctag": new["ctag"]})})
        db.commit()
        put(db, known_ctag=new["ctag"], known_etag=new["etag"], mark=mark, last_push=now_utc(), last_push_who=who)
        keep_known(base_dir, kept_written)
        _state(db, "ok")
        _trim(backups)
        return "done"
    finally:
        _remove(before)                                # the work copies never stay (found 2 Dec 2026: 24 left behind
        _remove(after)                                 # by updates OneDrive refused); after success they were moved
        put(db, running_until="")
        _lock.release()


def undo(db, change: dict, base_dir: str) -> str | None:
    """Put the file back as it was before that update, only while it is still exactly what the app wrote.
    -> an error key, or None when done."""
    before = json.loads(change.get("before") or "{}")
    after = json.loads(change.get("after") or "{}")
    backup = os.path.join(_work(base_dir), "backups", before.get("backup") or "-")
    if not os.path.isfile(backup):
        return "onedrive.e_undo_missing"
    try:
        it = od.item(db, get(db, "drive"), get(db, "item"))
        if it["ctag"] != after.get("ctag"):
            return "undo.changed_since"
        new = od.upload(db, get(db, "drive"), get(db, "item"), backup, it["etag"])
    except od.Changed:
        return "undo.changed_since"
    except od.OneDriveError as e:
        return str(e)
    put(db, known_ctag=new["ctag"], known_etag=new["etag"], mark=0)   # the app's changes go out again next time
    keep_known(base_dir, backup)
    return None


# ---------------------------------------------------------------- the timer (app.py starts it on this PC)

def due(last: str | None, every: dict, now: datetime) -> bool:
    if not last:
        return True
    return now >= datetime.fromisoformat(last) + timedelta(seconds=seconds(every))


def tick(db, base_dir: str) -> dict:
    """One look: check when due, update when due and changes are waiting. -> what was done (for tests)."""
    cfg = config(db)
    done = {"check": None, "push": None}
    if not cfg["connected"]:
        return done
    now = datetime.now(timezone.utc)
    try:
        # also while paused by "edits": a save that was only Excel working values out again lets the updates go on
        if cfg["check"]["on"] and due(cfg["last_check"], cfg["check"], now) and cfg["state"] != "import":
            done["check"] = check(db, base_dir)
            cfg = config(db)
        retry_at = get(db, "retry_at")
        waiting = cfg["state"] == "busy" and retry_at and now < datetime.fromisoformat(retry_at)
        if cfg["update"]["on"] and cfg["state"] in ("ok", "busy") and cfg["pending"] and not waiting and \
                due(cfg["last_push"], cfg["update"], now):
            last = db.value("SELECT MAX(at) FROM change_log WHERE entity NOT IN ('onedrive_excel', 'onedrive')")
            if not last or now - datetime.fromisoformat(last) >= timedelta(seconds=SETTLE_SECONDS):
                done["push"] = push(db, base_dir, "OneDrive (automatic)")
    except od.Busy as e:
        _state(db, "busy", str(e))
    except od.OneDriveError as e:
        _state(db, "signin" if str(e) == "onedrive.e_signin_needed" else "error", str(e))
    return done


def start_timer(app):
    """A background timer while the app runs on this PC (never online, never in tests)."""
    from .db import get_db

    def run():
        base = app.config.get("EXCEL_DIR") or os.path.join(os.path.dirname(app.root_path), "excel")
        while True:
            time.sleep(TICK_SECONDS)
            try:
                with app.app_context():
                    tick(get_db(), base)
            except Exception:                          # never stop the timer; the page shows the state
                app.logger.exception("OneDrive timer")
    threading.Thread(target=run, name="onedrive-timer", daemon=True).start()
