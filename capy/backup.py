"""Safety copies (guideline chapter 9): a checkpoint is a full copy of the app's data, kept in the database itself.
One is made before every big change (an import, a restore). The same format is the downloadable backup file, so
data can be exported, and restored here or in the online app."""
import json

from .db import BACKUP_TABLES, now_utc

FORMAT = "capy-course-manager-backup-1"
# never in a backup: each place keeps its own (0.17: the OneDrive sign-in, folder link and file: every "onedrive_" setting)
PRIVATE_SETTINGS = ("secret_key",)
PRIVATE_PREFIXES = ("onedrive_",)


def private(key: str) -> bool:
    return key in PRIVATE_SETTINGS or key.startswith(PRIVATE_PREFIXES)


def snapshot(db) -> dict:
    data = {"format": FORMAT, "at": now_utc(), "tables": {}}
    for table in BACKUP_TABLES:
        data["tables"][table] = db.all(f"SELECT * FROM {table} ORDER BY " + ("day" if table == "rates" else "id"))
    data["tables"]["settings"] = [r for r in db.all("SELECT * FROM settings ORDER BY key")
                                  if not private(r["key"])]
    return data


def counts(data: dict) -> dict:
    return {t: len(rows) for t, rows in data.get("tables", {}).items()}


def make_checkpoint(db, label: str) -> int:
    cid = db.insert("checkpoints", {"at": now_utc(), "label": label, "data": json.dumps(snapshot(db))})
    db.commit()
    return cid


def checkpoints(db) -> list[dict]:
    return db.all("SELECT id, at, label FROM checkpoints ORDER BY id DESC")


def check_backup(data) -> bool:
    core = ("users", "tutors", "students", "course_rates")            # tables added later may be missing
    return isinstance(data, dict) and data.get("format") == FORMAT and isinstance(data.get("tables"), dict) \
        and all(t in data["tables"] for t in core)


def restore(db, data: dict, user: dict):
    """Replace the app's data with `data`. The caller makes a checkpoint first, so this can be reversed."""
    tables = data["tables"]
    for table in reversed(BACKUP_TABLES):
        db.run(f"DELETE FROM {table}")
    for table in BACKUP_TABLES:
        for row in tables.get(table, []):
            cols = list(row)
            db.run(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                   *row.values())
        if db.pg and table != "rates":               # Postgres: new ids continue after the restored ones
            db.run(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                   f"COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)")
    for row in tables.get("settings", []):
        if not private(row["key"]):
            db.set_setting(row["key"], row["value"])
    db.insert("change_log", {"at": now_utc(), "user_id": user["id"], "who": user["name"], "entity": "backup",
                             "action": "restore", "after": json.dumps(counts(data))})
    db.commit()
