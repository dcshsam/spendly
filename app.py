from flask import Flask, render_template, request, redirect, url_for, session
from database.db import get_db, init_db, seed_db
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


@app.context_processor
def inject_user():
    return dict(current_user=get_current_user())


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not name:
        return render_template("register.html", error="Name is required", email=email)

    if len(password) < 8:
        return render_template("register.html", error="Password must be at least 8 characters", name=name, email=email)

    if password != confirm_password:
        return render_template("register.html", error="Passwords do not match", name=name, email=email)

    if "@" not in email or "." not in email.split("@")[1]:
        return render_template("register.html", error="Invalid email address", name=name, email=email)

    password_hash = generate_password_hash(password)

    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash)
        )
        conn.commit()
        conn.close()
    except sqlite3.IntegrityError:
        return render_template("register.html", error="Email already in use", name=name, email=email)

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Invalid email or password", email=email)

    session["user_id"] = user["id"]
    return redirect(url_for("profile"))


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    user = {
        "name": "Priya Sharma",
        "email": "priya@example.com",
        "member_since": "January 2025",
        "initials": "PS",
    }
    stats = {
        "total_spent": "₹5,399",
        "transaction_count": 8,
        "top_category": "Shopping",
    }
    transactions = [
        {"date": "15 Jun 2026", "description": "Lunch with colleagues", "category": "Food", "amount": "₹580"},
        {"date": "11 Jun 2026", "description": "Cotton kurtas from Fabindia", "category": "Shopping", "amount": "₹1,850"},
        {"date": "09 Jun 2026", "description": "Netflix subscription", "category": "Entertainment", "amount": "₹649"},
        {"date": "07 Jun 2026", "description": "Pharmacy – vitamins", "category": "Health", "amount": "₹450"},
        {"date": "05 Jun 2026", "description": "Electricity bill", "category": "Bills", "amount": "₹1,200"},
    ]
    categories = [
        {"name": "Shopping", "amount": "₹1,850", "pct": 34},
        {"name": "Bills", "amount": "₹1,200", "pct": 22},
        {"name": "Food", "amount": "₹900", "pct": 17},
        {"name": "Entertainment", "amount": "₹649", "pct": 12},
        {"name": "Health", "amount": "₹450", "pct": 8},
        {"name": "Other", "amount": "₹200", "pct": 4},
        {"name": "Transport", "amount": "₹150", "pct": 3},
    ]
    return render_template("profile.html",
                           user=user, stats=stats,
                           transactions=transactions, categories=categories)


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    with app.app_context():
        init_db()
        seed_db()
    app.run(debug=True, port=5001)
