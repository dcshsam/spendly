"""
Tests for the date-range filter on GET /profile.

Spec: .claude/specs/06-date-filter-profile-page.md

Seed values (amount/category/date) mirror database/db.py::seed_db() exactly,
read only to source expected numbers for assertions -- the filtering
*behavior* under test comes from the spec, not from database/queries.py or
app.py's implementation.
"""

import re
import sqlite3
from unittest.mock import patch

import pytest
from werkzeug.security import generate_password_hash

DEMO_EMAIL = "demo@spendly.com"
DEMO_PASSWORD = "demo123"

# (amount, category, date) -- copied from database/db.py::seed_db()
SEED_EXPENSES = [
    (320.0,  "Food",          "2026-06-01"),
    (150.0,  "Transport",     "2026-06-03"),
    (1200.0, "Bills",         "2026-06-05"),
    (450.0,  "Health",        "2026-06-07"),
    (649.0,  "Entertainment", "2026-06-09"),
    (1850.0, "Shopping",      "2026-06-11"),
    (200.0,  "Other",         "2026-06-13"),
    (580.0,  "Food",          "2026-06-15"),
]


# ------------------------------------------------------------------ #
# Fixtures                                                            #
# ------------------------------------------------------------------ #

class _NoCloseConnection:
    """Proxies a sqlite3.Connection but ignores close().

    sqlite3.Connection instances don't allow overriding close() directly
    (it's a read-only attribute on the C type), so app-level `conn.close()`
    calls need a wrapper to become no-ops instead.
    """

    def __init__(self, conn):
        object.__setattr__(self, "_conn", conn)

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self._conn, name)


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
    """
    Overrides conftest.py's `client` fixture for this module.

    app.py and database/queries.py both do `from database.db import get_db`,
    which copies an independent name binding into each module's own
    namespace -- patching `database.db.get_db` alone (as conftest.py's
    fixture does) never reaches those copies. All three call sites are
    patched here so the whole request (route + query helpers) reads the
    same in-memory `db_conn`.
    """
    # app.py/database/queries.py each call conn.close() at the end of every
    # request. That's harmless against a real file-backed connection, but
    # db_conn is a single shared :memory: connection -- closing it once would
    # destroy the database for the rest of the test. sqlite3.Connection
    # doesn't allow overriding close() on the instance (read-only attribute),
    # so hand out a thin proxy whose close() is a no-op instead; db_conn's
    # own teardown still closes the real connection.
    no_close_conn = _NoCloseConnection(db_conn)

    patchers = [
        patch("database.db.get_db", return_value=no_close_conn),
        patch("database.queries.get_db", return_value=no_close_conn),
        patch("app.get_db", return_value=no_close_conn),
    ]
    for p in patchers:
        p.start()
    yield app.test_client()
    for p in patchers:
        p.stop()


@pytest.fixture()
def seeded_client(client, db_conn):
    """Logged-in test client for a user with the exact seed_db() expenses."""
    db_conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", DEMO_EMAIL, generate_password_hash(DEMO_PASSWORD)),
    )
    user_id = db_conn.execute(
        "SELECT id FROM users WHERE email = ?", (DEMO_EMAIL,)
    ).fetchone()["id"]
    db_conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        [(user_id, amount, category, date, "seed expense") for amount, category, date in SEED_EXPENSES],
    )
    db_conn.commit()

    client.post("/login", data={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    return client


# ------------------------------------------------------------------ #
# HTML-parsing helpers                                                #
#                                                                      #
# These only read the rendered contract the spec describes: the three #
# stat cards, the transaction table, the category bars, the filter    #
# form's <input> fields, and the clear-filter link/text.              #
# ------------------------------------------------------------------ #

def _stat_values(html):
    """[total_spent, transaction_count, top_category] as shown in the stat cards."""
    return [m.decode() for m in re.findall(rb'<div class="stat-value">([^<]*)</div>', html)]


def _category_names(html):
    return [m.decode() for m in re.findall(rb'<div class="bar-label">([^<]*)</div>', html)]


def _category_pcts(html):
    return [int(m) for m in re.findall(rb'class="bar-fill[^"]*" style="width:\s*(\d+)%', html)]


def _amount_cells(html):
    return [m.decode() for m in re.findall(rb'<td class="amount">([^<]*)</td>', html)]


def _input_value(html, field_name):
    tag_match = re.search(('<input[^>]*name="%s"[^>]*>' % field_name).encode(), html)
    assert tag_match, f'expected an <input name="{field_name}"> on the profile page'
    value_match = re.search(rb'value="([^"]*)"', tag_match.group(0))
    return value_match.group(1).decode() if value_match else ""


# ------------------------------------------------------------------ #
# Auth guard                                                          #
# ------------------------------------------------------------------ #

class TestProfileFilterAuthGuard:
    def test_profile_unauthenticated_no_params_redirects_to_login(self, client):
        response = client.get("/profile", follow_redirects=False)
        assert response.status_code == 302, "Unauthenticated /profile must redirect"
        assert response.headers["Location"].endswith("/login")

    def test_profile_unauthenticated_with_filter_params_redirects_to_login(self, client):
        response = client.get(
            "/profile",
            query_string={"start": "2026-06-05", "end": "2026-06-11"},
            follow_redirects=False,
        )
        assert response.status_code == 302, "Filter query params must not bypass the auth guard"
        assert response.headers["Location"].endswith("/login")


# ------------------------------------------------------------------ #
# No params -> unfiltered behaviour unchanged                         #
# ------------------------------------------------------------------ #

class TestNoFilterUnchanged:
    def test_no_params_shows_full_history_and_totals(self, seeded_client):
        response = seeded_client.get("/profile")
        assert response.status_code == 200

        assert _stat_values(response.data) == ["₹5,399", "8", "Shopping"], (
            "With no filter, stats must reflect all 8 seed expenses"
        )
        assert len(_amount_cells(response.data)) == 8, "All 8 seed expenses should be listed"
        assert set(_category_names(response.data)) == {
            "Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other",
        }

    def test_no_params_hides_clear_filter_link(self, seeded_client):
        response = seeded_client.get("/profile")
        assert b"Clear filter" not in response.data, "Clear filter must not show without an active filter"

    def test_no_params_inputs_are_blank(self, seeded_client):
        response = seeded_client.get("/profile")
        assert _input_value(response.data, "start") == ""
        assert _input_value(response.data, "end") == ""


# ------------------------------------------------------------------ #
# Inclusive start+end range                                           #
# ------------------------------------------------------------------ #

class TestInclusiveRange:
    def test_inclusive_range_matches_spec_example(self, seeded_client):
        # DoD: start=2026-06-05&end=2026-06-11 -> Bills, Health, Entertainment,
        # Shopping totalling ₹4,149, top category Shopping.
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-05", "end": "2026-06-11"}
        )
        assert response.status_code == 200
        assert _stat_values(response.data) == ["₹4,149", "4", "Shopping"]

        amounts = _amount_cells(response.data)
        assert sorted(amounts) == sorted(["₹1,200", "₹450", "₹649", "₹1,850"])
        for excluded in ["₹320", "₹150", "₹200", "₹580"]:
            assert excluded not in amounts, f"{excluded} is outside the range and must be excluded"

        assert set(_category_names(response.data)) == {"Bills", "Health", "Entertainment", "Shopping"}

    def test_end_date_is_inclusive(self, seeded_client):
        # Expense dated exactly `end` (2026-06-11, Shopping ₹1,850) must be included.
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-11", "end": "2026-06-11"}
        )
        assert response.status_code == 200
        assert _amount_cells(response.data) == ["₹1,850"], "Expense dated exactly `end` must be included"

    def test_start_date_is_inclusive(self, seeded_client):
        # Expense dated exactly `start` (2026-06-05, Bills ₹1,200) must be included.
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-05", "end": "2026-06-05"}
        )
        assert response.status_code == 200
        assert _amount_cells(response.data) == ["₹1,200"], "Expense dated exactly `start` must be included"

    def test_range_shows_clear_filter_link(self, seeded_client):
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-05", "end": "2026-06-11"}
        )
        assert b"Clear filter" in response.data


# ------------------------------------------------------------------ #
# Calendar-valid but unpadded dates must be normalized before they    #
# hit the string-comparison SQL range filter                          #
# ------------------------------------------------------------------ #

class TestUnpaddedValidDates:
    def test_unpadded_month_and_day_still_matches(self, seeded_client):
        # "2026-6-11" is strptime-parseable and calendar-valid, but not the
        # zero-padded form stored in the DB ("2026-06-11"). A naive pass-
        # through would compare it as a raw string and silently exclude
        # rows it should match.
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-6-11", "end": "2026-6-11"}
        )
        assert response.status_code == 200
        assert _amount_cells(response.data) == ["₹1,850"], (
            "Unpadded but valid start/end dates must still match the "
            "zero-padded stored date"
        )

    def test_unpadded_date_prefills_normalized_value(self, seeded_client):
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-6-11", "end": "2026-6-11"}
        )
        assert _input_value(response.data, "start") == "2026-06-11"
        assert _input_value(response.data, "end") == "2026-06-11"


# ------------------------------------------------------------------ #
# Open-ended ranges                                                   #
# ------------------------------------------------------------------ #

class TestOpenEndedRange:
    def test_only_start_includes_on_or_after(self, seeded_client):
        response = seeded_client.get("/profile", query_string={"start": "2026-06-15"})
        assert response.status_code == 200
        assert _amount_cells(response.data) == ["₹580"], "Only the 2026-06-15 expense is on/after start"
        assert _stat_values(response.data) == ["₹580", "1", "Food"]

    def test_only_end_includes_on_or_before(self, seeded_client):
        response = seeded_client.get("/profile", query_string={"end": "2026-06-05"})
        assert response.status_code == 200
        assert sorted(_amount_cells(response.data)) == sorted(["₹320", "₹150", "₹1,200"])
        assert _stat_values(response.data) == ["₹1,670", "3", "Bills"]


# ------------------------------------------------------------------ #
# No matching expenses                                                #
# ------------------------------------------------------------------ #

class TestEmptyRange:
    def test_no_matches_returns_zeros_not_error(self, seeded_client):
        response = seeded_client.get(
            "/profile", query_string={"start": "2099-01-01", "end": "2099-01-02"}
        )
        assert response.status_code == 200, "An empty result set must not raise a 500"
        assert _stat_values(response.data) == ["₹0", "0", "—"], (
            "No-match range must report zero totals/count and the no-data placeholder"
        )
        assert _amount_cells(response.data) == [], "Transaction list must be empty"
        assert _category_names(response.data) == [], "Category breakdown must be empty"

    def test_no_matches_shows_clear_filter_link(self, seeded_client):
        # Filter is syntactically active (params supplied and valid) even though
        # no rows match, so the user still needs a way back to the full view.
        response = seeded_client.get(
            "/profile", query_string={"start": "2099-01-01", "end": "2099-01-02"}
        )
        assert b"Clear filter" in response.data


# ------------------------------------------------------------------ #
# Malformed / invalid dates fall back to unfiltered                   #
# ------------------------------------------------------------------ #

class TestMalformedDatesFallBackToUnfiltered:
    @pytest.mark.parametrize("field", ["start", "end"])
    @pytest.mark.parametrize(
        "bad_value",
        ["not-a-date", "2026/06/05", "2026-13-01", "2026-02-30"],
        ids=["wrong-format", "wrong-separators", "invalid-month", "invalid-day"],
    )
    def test_malformed_value_ignored_shows_unfiltered_data(self, seeded_client, field, bad_value):
        response = seeded_client.get("/profile", query_string={field: bad_value})

        assert response.status_code == 200, "Malformed date must never cause a 500"
        assert _stat_values(response.data) == ["₹5,399", "8", "Shopping"], (
            "Should fall back to the full unfiltered totals"
        )
        assert len(_amount_cells(response.data)) == 8

    def test_malformed_value_hides_clear_filter(self, seeded_client):
        response = seeded_client.get("/profile", query_string={"start": "not-a-date"})
        assert b"Clear filter" not in response.data, (
            "A malformed date falls back to the unfiltered view, so no filter is treated as active"
        )


# ------------------------------------------------------------------ #
# Category breakdown percentages sum to 100 for filtered sets         #
# ------------------------------------------------------------------ #

class TestCategoryPercentagesSumTo100:
    def test_dod_example_range_percentages_sum_to_100(self, seeded_client):
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-05", "end": "2026-06-11"}
        )
        pcts = _category_pcts(response.data)
        assert len(pcts) == 4
        assert sum(pcts) == 100

    def test_open_ended_range_percentages_sum_to_100(self, seeded_client):
        # start=2026-06-07 (open end) -> Health, Entertainment, Shopping, Other, Food
        response = seeded_client.get("/profile", query_string={"start": "2026-06-07"})
        pcts = _category_pcts(response.data)
        assert len(pcts) == 5
        assert sum(pcts) == 100


# ------------------------------------------------------------------ #
# Filter form pre-fill                                                #
# ------------------------------------------------------------------ #

class TestFilterFormPrefill:
    def test_inputs_prefilled_with_active_start_and_end(self, seeded_client):
        response = seeded_client.get(
            "/profile", query_string={"start": "2026-06-05", "end": "2026-06-11"}
        )
        assert _input_value(response.data, "start") == "2026-06-05"
        assert _input_value(response.data, "end") == "2026-06-11"

    def test_inputs_prefilled_with_open_ended_start_only(self, seeded_client):
        response = seeded_client.get("/profile", query_string={"start": "2026-06-15"})
        assert _input_value(response.data, "start") == "2026-06-15"
        assert _input_value(response.data, "end") == ""

    def test_inputs_prefilled_with_open_ended_end_only(self, seeded_client):
        response = seeded_client.get("/profile", query_string={"end": "2026-06-05"})
        assert _input_value(response.data, "start") == ""
        assert _input_value(response.data, "end") == "2026-06-05"
