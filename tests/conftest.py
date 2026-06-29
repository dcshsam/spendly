import pytest
import sqlite3
from unittest.mock import patch
from app import app as flask_app


@pytest.fixture()
def app():
    flask_app.config.update({"TESTING": True, "SECRET_KEY": "test-secret"})
    yield flask_app


@pytest.fixture()
def db_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            description TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    yield conn
    conn.close()


@pytest.fixture()
def client(app, db_conn):
    patch_db_module = patch("database.db.get_db", return_value=db_conn)
    patch_db_module.start()
    yield app.test_client()
    patch_db_module.stop()
