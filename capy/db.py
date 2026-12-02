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
  last_login TEXT, created_at TEXT, parent_name TEXT, address TEXT, birth_date TEXT, level TEXT, note TEXT,
  is_practice INTEGER);
CREATE TABLE IF NOT EXISTS tutors (
  id {pk}, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id), slip_name TEXT, admin_fee_free INTEGER DEFAULT 0,
  bank TEXT, account_number TEXT, account_holder TEXT, started_on TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS tutor_courses (
  id {pk}, tutor_id INTEGER NOT NULL REFERENCES tutors(id), subject TEXT NOT NULL, UNIQUE (tutor_id, subject));
CREATE TABLE IF NOT EXISTS course_rates (
  id {pk}, subject TEXT NOT NULL, class_type TEXT NOT NULL, price INTEGER, admin_fee INTEGER,
  UNIQUE (subject, class_type));
CREATE TABLE IF NOT EXISTS students (
  id {pk}, user_id INTEGER NOT NULL REFERENCES users(id), tutor_id INTEGER REFERENCES tutors(id),
  class_type TEXT, subject TEXT, price INTEGER, admin_fee INTEGER, price_currency TEXT DEFAULT 'IDR',
  status TEXT DEFAULT 'active', start_date TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS slots (
  id {pk}, student_id INTEGER NOT NULL REFERENCES students(id), weekday INTEGER NOT NULL, start_time TEXT NOT NULL,
  minutes INTEGER NOT NULL DEFAULT 60, tz TEXT NOT NULL DEFAULT '+7', valid_from TEXT, valid_until TEXT,
  active INTEGER DEFAULT 1, created_on TEXT);
CREATE TABLE IF NOT EXISTS lessons (
  id {pk}, student_id INTEGER NOT NULL REFERENCES students(id), tutor_id INTEGER REFERENCES tutors(id),
  slot_id INTEGER REFERENCES slots(id), slot_day TEXT, day TEXT NOT NULL, start_time TEXT NOT NULL,
  start_utc TEXT NOT NULL, minutes INTEGER NOT NULL, tz TEXT NOT NULL, status TEXT DEFAULT 'scheduled',
  attendance TEXT, sessions INTEGER, topic TEXT, notes TEXT, homework TEXT, reported_at TEXT, reported_by TEXT,
  reply TEXT, reply_at TEXT, price INTEGER, note TEXT, edited INTEGER,
  pay_status TEXT, paid_how TEXT, payment_id INTEGER, paid_at TEXT, paid_into TEXT, pay_note TEXT,
  UNIQUE (slot_id, slot_day));
CREATE INDEX IF NOT EXISTS lessons_start ON lessons (start_utc);
CREATE TABLE IF NOT EXISTS payment_accounts (
  id {pk}, name TEXT NOT NULL UNIQUE, bank TEXT, account_number TEXT, holder TEXT, currency TEXT DEFAULT 'IDR',
  show_students INTEGER DEFAULT 1, active INTEGER DEFAULT 1, note TEXT);
CREATE TABLE IF NOT EXISTS payments (
  id {pk}, user_id INTEGER NOT NULL REFERENCES users(id), amount INTEGER, currency TEXT DEFAULT 'IDR',
  amount_other INTEGER, file TEXT, file_type TEXT, note TEXT, sent_at TEXT NOT NULL, status TEXT DEFAULT 'pending',
  checked_by TEXT, checked_at TEXT, paid_into TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS payment_lessons (
  id {pk}, payment_id INTEGER NOT NULL REFERENCES payments(id), lesson_id INTEGER NOT NULL REFERENCES lessons(id),
  UNIQUE (payment_id, lesson_id));
CREATE TABLE IF NOT EXISTS pay_records (
  id {pk}, tutor_id INTEGER NOT NULL REFERENCES tutors(id), day TEXT, kind TEXT NOT NULL DEFAULT 'Lesson',
  student_id INTEGER REFERENCES students(id), student_name TEXT, sessions REAL, price INTEGER, pay INTEGER,
  paid_into TEXT, note TEXT, received INTEGER, received_on TEXT, source TEXT NOT NULL DEFAULT 'app',
  excel_year INTEGER, excel_area INTEGER, excel_row INTEGER, created_at TEXT, created_by TEXT);
CREATE INDEX IF NOT EXISTS pay_records_month ON pay_records (tutor_id, day);
CREATE TABLE IF NOT EXISTS salary_payments (
  id {pk}, tutor_id INTEGER NOT NULL REFERENCES tutors(id), month TEXT NOT NULL, paid_on TEXT, amount INTEGER,
  paid_from TEXT, note TEXT, source TEXT NOT NULL DEFAULT 'app', excel_year INTEGER, excel_row INTEGER,
  created_at TEXT, created_by TEXT);
CREATE TABLE IF NOT EXISTS reminders_sent (
  id {pk}, person_id INTEGER NOT NULL REFERENCES users(id), stage TEXT NOT NULL, lesson_keys TEXT NOT NULL,
  amount INTEGER, sent_at TEXT NOT NULL, sent_by TEXT);
CREATE TABLE IF NOT EXISTS expenses (
  id {pk}, day TEXT NOT NULL, category TEXT NOT NULL, what TEXT NOT NULL, amount INTEGER NOT NULL, paid_from TEXT,
  note TEXT, removed INTEGER DEFAULT 0, source TEXT NOT NULL DEFAULT 'app', excel_year INTEGER, excel_row INTEGER,
  created_at TEXT, created_by TEXT, is_practice INTEGER);
CREATE INDEX IF NOT EXISTS expenses_day ON expenses (day);
CREATE TABLE IF NOT EXISTS expense_categories (id {pk}, name TEXT NOT NULL, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS teaching_hours (
  id {pk}, tutor_id INTEGER NOT NULL REFERENCES tutors(id), weekday INTEGER NOT NULL, start_time TEXT NOT NULL,
  end_time TEXT NOT NULL, tz TEXT NOT NULL DEFAULT '+7', removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS monthly_reports_shared (
  id {pk}, person_id INTEGER NOT NULL REFERENCES users(id), month TEXT NOT NULL, shared_at TEXT NOT NULL,
  shared_by TEXT);
CREATE TABLE IF NOT EXISTS syllabus_units (
  id {pk}, course_id INTEGER NOT NULL REFERENCES students(id), position INTEGER NOT NULL DEFAULT 0, title TEXT NOT NULL,
  note TEXT, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS materials (
  id {pk}, course_id INTEGER NOT NULL REFERENCES students(id), title TEXT NOT NULL, url TEXT NOT NULL, unit_id INTEGER,
  note TEXT, removed INTEGER DEFAULT 0, created_at TEXT, created_by TEXT);
CREATE TABLE IF NOT EXISTS tasks (
  id {pk}, course_id INTEGER NOT NULL REFERENCES students(id), title TEXT NOT NULL, details TEXT, due_date TEXT,
  unit_id INTEGER, url TEXT, given_on TEXT, given_by TEXT, done_at TEXT, student_note TEXT, work_url TEXT,
  score INTEGER, feedback TEXT, scored_at TEXT, scored_by TEXT, removed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS export_log (
  id {pk}, made_at TEXT, made_by TEXT, file TEXT NOT NULL, practice INTEGER DEFAULT 0, size INTEGER, previous_id INTEGER,
  note TEXT, snapshot TEXT);
CREATE TABLE IF NOT EXISTS import_log (
  id {pk}, at TEXT, who TEXT, file TEXT, note TEXT, counts TEXT);
CREATE TABLE IF NOT EXISTS login_failures (id {pk}, ip TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS login_failures_ip ON login_failures (ip, at);
CREATE TABLE IF NOT EXISTS images (
  id {pk}, kind TEXT NOT NULL, mime TEXT NOT NULL, data TEXT NOT NULL, width INTEGER, height INTEGER, sha TEXT,
  source TEXT, created_at TEXT, created_by TEXT);
CREATE TABLE IF NOT EXISTS rates (day TEXT PRIMARY KEY, idr_per_ntd TEXT NOT NULL, fetched_at TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS change_log (
  id {pk}, at TEXT NOT NULL, user_id INTEGER, who TEXT, entity TEXT NOT NULL, row_id INTEGER, action TEXT NOT NULL,
  before TEXT, after TEXT, undone INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS checkpoints (id {pk}, at TEXT NOT NULL, label TEXT, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS name_aliases (
  id {pk}, tutor_id INTEGER NOT NULL, old_name TEXT NOT NULL, course_id INTEGER NOT NULL, at TEXT);
"""
# name_aliases (0.17, owner 2 Dec 2026): a course's written name before an import changed it (e.g. its Setup row got
# another child's full name): lesson rows of that tutor still written the old way find their course and are renamed.
# A row of `students` is ONE COURSE of a person (tutor, subject, class type, price, admin fee, status), like a row of
# the Excel's Students list; the person (sign-in, contact) is the `users` row. Weekly times and lessons
# point to the course (their column is still called student_id).
ADDED_COLUMNS = [("slots", "created_on", "TEXT"),           # (table, column, type), oldest first
                 # parent_name: no longer used (0.9: student and parents share the student account, owner);
                 # kept so older databases and backups still load
                 ("users", "parent_name", "TEXT"), ("users", "address", "TEXT"), ("users", "birth_date", "TEXT"),
                 ("users", "level", "TEXT"), ("users", "note", "TEXT"), ("lessons", "edited", "INTEGER"),
                 # milestone 3: pay before the lesson
                 ("lessons", "pay_status", "TEXT"), ("lessons", "paid_how", "TEXT"), ("lessons", "payment_id", "INTEGER"),
                 ("lessons", "paid_at", "TEXT"), ("lessons", "paid_into", "TEXT"), ("lessons", "pay_note", "TEXT"),
                 # 27 Nov 2026: practice (made-up) people for testing; never in the Excel copy, removed in one step
                 ("users", "is_practice", "INTEGER"),
                 # 0.9: a lesson report shared with the student (WhatsApp), when
                 ("lessons", "report_shared_at", "TEXT"),
                 # 0.10: practice (made-up) expenses, never in the Excel copy, removed with the practice data
                 ("expenses", "is_practice", "INTEGER"),
                 # 0.10: each account's opening balance (in its currency) on a date: balance now = that + cash in
                 # - salaries paid - operating expenses after that date (owner, 27 Nov 2026)
                 ("payment_accounts", "opening_balance", "INTEGER"), ("payment_accounts", "opening_date", "TEXT"),
                 # 0.12: the syllabus unit a lesson covered (Learning, milestone 10)
                 ("lessons", "unit_id", "INTEGER"),
                 # 0.15 (owner, 29 Nov 2026): the student's full name and LINE ID (phone = the WhatsApp number), and
                 # each course's own nickname (Setup P: one child can have a different nickname with each teacher)
                 ("users", "full_name", "TEXT"), ("users", "line_id", "TEXT"), ("students", "nickname", "TEXT")]
STUDENT_COURSE_COLUMNS = ("id", "user_id", "tutor_id", "class_type", "subject", "price", "admin_fee",
                          "price_currency", "status", "start_date", "note")
# Tables in a backup / checkpoint, in an order that respects their links.
BACKUP_TABLES = ("users", "tutors", "tutor_courses", "course_rates", "students", "slots", "lessons",
                 "payment_accounts", "payments", "payment_lessons", "pay_records", "salary_payments", "images",
                 "reminders_sent", "monthly_reports_shared", "syllabus_units", "materials", "tasks", "expenses", "expense_categories", "teaching_hours", "rates", "change_log", "name_aliases")
# export_log / import_log (0.14) are not in backups: they describe the files on this PC, which backups don't hold.
# images: the brand logo (Settings → Brand), kept in the database so it works the same online; old ones stay for undo.
# pay_records: the rows of a tutor's pay that are not app lessons (milestone 4): bonuses and corrections typed in the
# app (source 'app'), and the rows of the Excel's tutor areas read by the import (source 'excel': lessons, bonuses,
# corrections; never written back, they are already there). salary_payments: like Excel RECORDS U:Z.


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
        # Columns added after a table was first made: add them to an older database (data is kept).
        for table, column, kind in ADDED_COLUMNS:
            try:
                self.run(f"SELECT {column} FROM {table} LIMIT 1")
            except Exception:
                self.rollback()
                self.run(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")
                self.commit()
        self._students_become_courses()
        self._accounts_become_rows()

    def _accounts_become_rows(self):
        """Once (27 Nov 2026): the old one-per-line 'accounts' setting becomes a list of account rows."""
        text = self.setting("accounts")
        if not text or self.value("SELECT COUNT(*) FROM payment_accounts"):
            return
        for name in dict.fromkeys(a.strip() for a in text.splitlines() if a.strip()):
            self.insert("payment_accounts", {"name": name, "currency": "NTD" if "ntd" in name.lower() else "IDR"})
        self.commit()

    def _students_become_courses(self):
        """Once, for a database from before 26 Nov 2026: one person may have several courses. The person details
        (parent, address, birth date, level) move to the person; `students` keeps only the course."""
        try:
            self.run("SELECT parent_name FROM students LIMIT 1")
        except Exception:
            self.rollback()
            return                                          # already done (or a new database)
        for r in self.all("SELECT user_id, parent_name, address, birth_date, level FROM students"):
            self.run("UPDATE users SET parent_name = ?, address = ?, birth_date = ?, level = ? WHERE id = ?",
                     r["parent_name"], r["address"], r["birth_date"], r["level"], r["user_id"])
        cols = ", ".join(STUDENT_COURSE_COLUMNS)
        if self.pg:
            self.run("ALTER TABLE students DROP CONSTRAINT IF EXISTS students_user_id_key")
            self.run("ALTER TABLE students DROP COLUMN parent_name, DROP COLUMN address, DROP COLUMN birth_date, "
                     "DROP COLUMN level")
            self.commit()
            return
        self.commit()
        self.conn.execute("PRAGMA foreign_keys = OFF")
        self.run("CREATE TABLE students_new (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL "
                 "REFERENCES users(id), tutor_id INTEGER REFERENCES tutors(id), class_type TEXT, subject TEXT, "
                 "price INTEGER, admin_fee INTEGER, price_currency TEXT DEFAULT 'IDR', status TEXT DEFAULT 'active', "
                 "start_date TEXT, note TEXT)")
        self.run(f"INSERT INTO students_new ({cols}) SELECT {cols} FROM students")
        self.run("DROP TABLE students")
        self.run("ALTER TABLE students_new RENAME TO students")
        self.commit()
        self.conn.execute("PRAGMA foreign_keys = ON")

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
