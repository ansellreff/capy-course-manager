"""One small database layer for both places the app runs:
- on this PC: a SQLite file in data/ (private, never committed);
- online: the Neon Postgres database (DATABASE_URL, set by Vercel).
SQL is written once with ? placeholders; for Postgres they become %s."""
import os
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS users (
  id {pk}, role TEXT NOT NULL, name TEXT NOT NULL, email TEXT, phone TEXT,
  code TEXT UNIQUE NOT NULL, password_hash TEXT,
  lang TEXT DEFAULT 'en', currency TEXT DEFAULT 'IDR', tz TEXT DEFAULT '+7', theme TEXT DEFAULT 'auto',
  active INTEGER DEFAULT 1, failed INTEGER DEFAULT 0, locked_until TEXT,
  last_login TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS tutors (
  id {pk}, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id), slip_name TEXT, admin_fee_free INTEGER DEFAULT 0,
  bank TEXT, account_number TEXT, account_holder TEXT, started_on TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS tutor_courses (
  id {pk}, tutor_id INTEGER NOT NULL REFERENCES tutors(id), subject TEXT NOT NULL, UNIQUE (tutor_id, subject));
CREATE TABLE IF NOT EXISTS course_rates (
  id {pk}, subject TEXT NOT NULL, class_type TEXT NOT NULL, price INTEGER, admin_fee INTEGER,
  UNIQUE (subject, class_type));
CREATE TABLE IF NOT EXISTS students (
  id {pk}, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id), tutor_id INTEGER REFERENCES tutors(id),
  class_type TEXT, subject TEXT, price INTEGER, admin_fee INTEGER, price_currency TEXT DEFAULT 'IDR',
  status TEXT DEFAULT 'active', level TEXT, parent_name TEXT, address TEXT, birth_date TEXT, start_date TEXT,
  note TEXT);
CREATE TABLE IF NOT EXISTS rates (day TEXT PRIMARY KEY, idr_per_ntd TEXT NOT NULL, fetched_at TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS change_log (
  id {pk}, at TEXT NOT NULL, user_id INTEGER, who TEXT, entity TEXT NOT NULL, row_id INTEGER, action TEXT NOT NULL,
  before TEXT, after TEXT, undone INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS checkpoints (id {pk}, at TEXT NOT NULL, label TEXT, data TEXT NOT NULL);
"""
# Tables in a backup / checkpoint, in an order that respects their links.
BACKUP_TABLES = ("users", "tutors", "tutor_courses", "course_rates", "students", "rates", "change_log")


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class DB:
    def __init__(self, url: str | None, path: str):
        self.pg = bool(url)
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            # prepare_threshold=None: Neon's pooled connection (PgBouncer) must not get server-side prepared statements
            self.conn = psycopg.connect(url, row_factory=dict_row, prepare_threshold=None, connect_timeout=10)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.conn = sqlite3.connect(path)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON")

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.pg else sql

    def run(self, sql: str, *args):
        return self.conn.execute(self._sql(sql), args)

    def all(self, sql: str, *args) -> list[dict]:
        return [dict(r) for r in self.run(sql, *args).fetchall()]

    def one(self, sql: str, *args) -> dict | None:
        r = self.run(sql, *args).fetchone()
        return dict(r) if r else None

    def value(self, sql: str, *args):
        r = self.one(sql, *args)
        return next(iter(r.values())) if r else None

    def insert(self, table: str, values: dict) -> int:
        cols = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        return self.one(f"INSERT INTO {table} ({cols}) VALUES ({marks}) RETURNING id", *values.values())["id"]

    def update(self, table: str, row_id: int, values: dict, key: str = "id"):
        if values:
            sets = ", ".join(f"{c} = ?" for c in values)
            self.run(f"UPDATE {table} SET {sets} WHERE {key} = ?", *values.values(), row_id)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()

    def create_schema(self):
        pk = "BIGSERIAL PRIMARY KEY" if self.pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
        for statement in SCHEMA.format(pk=pk).split(";"):
            if statement.strip():
                self.run(statement)
        self.commit()

    # settings: one key/value table, read through here only
    def setting(self, key: str, default=None):
        v = self.value("SELECT value FROM settings WHERE key = ?", key)
        return default if v is None else v

    def set_setting(self, key: str, value):
        self.run("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                 key, None if value is None else str(value))


def get_db() -> DB:
    if "db" not in g:
        cfg = current_app.config
        g.db = DB(cfg.get("DATABASE_URL"), cfg["SQLITE_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
