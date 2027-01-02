from datetime import date

import pytest

from app import create_app, dates
from app.config import Config
from app.db import get_db

MONDAY = date(2027, 1, 4)


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A fresh app on a temporary database, with the clock set to a Monday."""

    class TestConfig(Config):
        TESTING = True
        SECRET_KEY = "test"
        DATABASE_PATH = str(tmp_path / "test.db")
        SESSION_COOKIE_SECURE = False
        WTF_CSRF_ENABLED = False  # test_csrf_is_required turns it back on
        ALLOW_ANY_DAY = False
        CLIENT_IP_HEADER = None

    monkeypatch.setattr(dates, "today", lambda: MONDAY)
    app = create_app(TestConfig)
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    assert runner.invoke(args=["seed-kids"]).exit_code == 0
    with app.app_context():
        db = get_db()
        db.execute(
            """INSERT INTO users (id, name, password_hash, role)
               VALUES (1, 'Coach', 'x', 'coach'), (2, 'Admin', 'x', 'admin')"""
        )
        db.commit()
    return app


@pytest.fixture
def guest(app):
    return app.test_client()


def logged_in(app, user_id):
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


@pytest.fixture
def coach(app):
    return logged_in(app, 1)


@pytest.fixture
def admin(app):
    return logged_in(app, 2)


@pytest.fixture
def execute(app):
    """Change the database directly."""

    def run(sql, *args):
        with app.app_context():
            get_db().execute(sql, args)
            get_db().commit()

    return run


@pytest.fixture
def query(app):
    """Run a SELECT and get plain tuples back."""

    def run(sql, *args):
        with app.app_context():
            return [tuple(row) for row in get_db().execute(sql, args)]

    return run
