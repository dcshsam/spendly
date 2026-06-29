import pytest
from database.queries import get_user_by_id, get_summary_stats, get_recent_transactions, get_category_breakdown
from werkzeug.security import generate_password_hash
from unittest.mock import patch
import sqlite3


@pytest.fixture
def in_memory_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute("""
        CREATE TABLE users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            email         TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE TABLE expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            category    TEXT    NOT NULL,
            date        TEXT    NOT NULL,
            description TEXT,
            created_at  TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()

    yield conn
    conn.close()


class TestGetUserById:
    def test_get_user_by_id_success(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            ("Alice Sharma", "alice@example.com", "hashed", "2025-06-15 10:00:00")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            user = get_user_by_id(1)
            assert user is not None
            assert user["name"] == "Alice Sharma"
            assert user["email"] == "alice@example.com"
            assert user["member_since"] == "June 2025"
            assert user["initials"] == "AS"

    def test_get_user_by_id_not_found(self, in_memory_db):
        with patch("database.queries.get_db", return_value=in_memory_db):
            user = get_user_by_id(999)
            assert user is None


class TestGetSummaryStats:
    def test_get_summary_stats_with_expenses(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@example.com", "hashed")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 1000.0, "Food", "2026-06-01", "Lunch")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 2000.0, "Bills", "2026-06-02", "Electricity")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            stats = get_summary_stats(1)
            assert stats["total_spent"] == "₹3,000"
            assert stats["transaction_count"] == 2
            assert stats["top_category"] == "Bills"

    def test_get_summary_stats_no_expenses(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Empty User", "empty@example.com", "hashed")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            stats = get_summary_stats(1)
            assert stats["total_spent"] == "₹0"
            assert stats["transaction_count"] == 0
            assert stats["top_category"] == "—"


class TestGetRecentTransactions:
    def test_get_recent_transactions_ordered_newest_first(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@example.com", "hashed")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 500.0, "Food", "2026-06-01", "Breakfast")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 1000.0, "Bills", "2026-06-05", "Electricity")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            txns = get_recent_transactions(1)
            assert len(txns) == 2
            assert txns[0]["date"] == "05 Jun 2026"
            assert txns[0]["amount"] == "₹1,000"
            assert txns[1]["date"] == "01 Jun 2026"
            assert txns[1]["amount"] == "₹500"

    def test_get_recent_transactions_no_expenses(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Empty User", "empty@example.com", "hashed")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            txns = get_recent_transactions(1)
            assert txns == []


class TestGetCategoryBreakdown:
    def test_get_category_breakdown_percentages_sum_to_100(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@example.com", "hashed")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 6000.0, "Bills", "2026-06-01", "Electricity")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 2000.0, "Food", "2026-06-02", "Groceries")
        )
        in_memory_db.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
            (1, 2000.0, "Transport", "2026-06-03", "Cab")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            cats = get_category_breakdown(1)
            assert len(cats) == 3
            assert cats[0]["name"] == "Bills"
            assert sum(c["pct"] for c in cats) == 100
            assert all(isinstance(c["pct"], int) for c in cats)

    def test_get_category_breakdown_no_expenses(self, in_memory_db):
        in_memory_db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Empty User", "empty@example.com", "hashed")
        )
        in_memory_db.commit()

        with patch("database.queries.get_db", return_value=in_memory_db):
            cats = get_category_breakdown(1)
            assert cats == []


class TestProfileRoute:
    def test_profile_unauthenticated_redirects_to_login(self, client):
        response = client.get("/profile", follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")
