"""Test helpers: every test gets its own empty database in a temporary folder (never the owner's data)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("VERCEL", None)
os.environ.pop("DATABASE_URL", None)

from capy import create_app  # noqa: E402

CSRF = "test-csrf"


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "SQLITE_PATH": str(tmp_path / "test.sqlite3"), "DATABASE_URL": None,
                       "EXCEL_DIR": str(tmp_path / "excel"),           # never the owner's excel/ folder
                       "UPLOAD_DIR": str(tmp_path / "uploads")})       # never the owner's data/uploads (28 Nov 2026)


@pytest.fixture
def client(app):
    c = app.test_client()
    with c.session_transaction() as s:
        s["csrf"] = CSRF
    return c


def post(client, url, data=None, **kw):
    data = dict(data or {})
    data["csrf"] = CSRF
    return client.post(url, data=data, **kw)


def keep_csrf(client):
    """Signing in clears the session; put the test's form key back."""
    with client.session_transaction() as s:
        s["csrf"] = CSRF


@pytest.fixture
def admin(client):
    r = post(client, "/setup", {"name": "Owner", "email": "owner@example.com", "password": "secret123",
                                "password2": "secret123"})
    assert r.status_code == 302
    keep_csrf(client)
    return client
