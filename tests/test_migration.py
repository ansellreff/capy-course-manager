"""An older database (one student row per person, person details on the student) is converted once, keeping its
data: the person details move to the person, the course stays, a second course becomes possible."""
import sqlite3

from capy import create_app
from capy.db import get_db

OLD = """
CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, name TEXT NOT NULL, email TEXT,
  phone TEXT, code TEXT UNIQUE NOT NULL, password_hash TEXT, lang TEXT DEFAULT 'en', currency TEXT DEFAULT 'IDR',
  tz TEXT DEFAULT '+7', theme TEXT DEFAULT 'auto', active INTEGER DEFAULT 1, failed INTEGER DEFAULT 0,
  locked_until TEXT, last_login TEXT, created_at TEXT);
CREATE TABLE students (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
  tutor_id INTEGER, class_type TEXT, subject TEXT, price INTEGER, admin_fee INTEGER, price_currency TEXT DEFAULT 'IDR',
  status TEXT DEFAULT 'active', level TEXT, parent_name TEXT, address TEXT, birth_date TEXT, start_date TEXT,
  note TEXT);
INSERT INTO users (role, name, code) VALUES ('student', 'Old Student', 'OLDCODE1');
INSERT INTO students (user_id, class_type, price, status, level, parent_name, address, birth_date, note)
  VALUES (1, 'Private', 60000, 'active', 'SD 4', 'Old Parent', 'Old Street 1', '2015-03-02', 'keep me');
"""


def test_old_database_is_converted_once_and_keeps_its_data(tmp_path):
    path = tmp_path / "old.sqlite3"
    con = sqlite3.connect(path)
    con.executescript(OLD)
    con.commit()
    con.close()
    for _ in range(2):                                   # a second start changes nothing
        app = create_app({"TESTING": True, "SQLITE_PATH": str(path), "DATABASE_URL": None})
    with app.app_context():
        db = get_db()
        person = db.one("SELECT * FROM users WHERE id = 1")
        course = db.one("SELECT * FROM students WHERE user_id = 1")
        assert (person["parent_name"], person["address"], person["birth_date"], person["level"]) == \
            ("Old Parent", "Old Street 1", "2015-03-02", "SD 4")
        assert (course["price"], course["class_type"], course["note"]) == (60000, "Private", "keep me")
        db.insert("students", {"user_id": 1, "class_type": "Group", "status": "active"})      # a second course
        db.commit()
        assert db.value("SELECT COUNT(*) FROM students WHERE user_id = 1") == 2
