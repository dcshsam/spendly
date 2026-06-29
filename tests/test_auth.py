import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture()
def setup_user(db_conn):
    db_conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.com", generate_password_hash("demo123"))
    )
    db_conn.commit()


class TestLogin:
    def test_get_login(self, client):
        response = client.get("/login")
        assert response.status_code == 200
        assert b"Welcome back" in response.data

    def test_post_login_success(self, client, setup_user):
        response = client.post("/login", data={
            "email": "demo@spendly.com",
            "password": "demo123"
        }, follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/profile")

    def test_post_login_wrong_password(self, client, setup_user):
        response = client.post("/login", data={
            "email": "demo@spendly.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 200
        assert b"Invalid email or password" in response.data
        assert b"demo@spendly.com" in response.data

    def test_post_login_unknown_email(self, client, setup_user):
        response = client.post("/login", data={
            "email": "unknown@example.com",
            "password": "anypassword"
        })
        assert response.status_code == 200
        assert b"Invalid email or password" in response.data

    def test_post_login_empty_fields(self, client, setup_user):
        response = client.post("/login", data={
            "email": "",
            "password": ""
        })
        assert response.status_code == 200
        assert b"Invalid email or password" in response.data


class TestLogout:
    def test_logout_redirects(self, client, setup_user):
        client.post("/login", data={
            "email": "demo@spendly.com",
            "password": "demo123"
        })
        response = client.get("/logout", follow_redirects=False)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/")

    def test_logout_clears_session(self, client, setup_user):
        client.post("/login", data={
            "email": "demo@spendly.com",
            "password": "demo123"
        }, follow_redirects=True)

        response = client.get("/logout", follow_redirects=True)
        assert b"Sign in" in response.data
        assert b"Get started" in response.data
        assert b"Log out" not in response.data or b"Demo" not in response.data
