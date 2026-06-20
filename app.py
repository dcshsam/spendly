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
    return redirect(url_for("landing"))


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))
    stats = {
        "total_spent": 5399.00,
        "transaction_count": 8,
        "top_category": "Shopping",
    }
    recent_expenses = [
        {"date": "15 Jun 2026", "description": "Lunch with colleagues",      "category": "Food",          "amount": 580.00},
        {"date": "11 Jun 2026", "description": "Cotton kurtas from Fabindia", "category": "Shopping",      "amount": 1850.00},
        {"date": "09 Jun 2026", "description": "Netflix subscription",        "category": "Entertainment", "amount": 649.00},
        {"date": "07 Jun 2026", "description": "Pharmacy - vitamins",         "category": "Health",        "amount": 450.00},
        {"date": "05 Jun 2026", "description": "Electricity bill",            "category": "Bills",         "amount": 1200.00},
    ]
    categories = [
        {"name": "Shopping",      "total": 1850.00, "pct": 100},
        {"name": "Bills",         "total": 1200.00, "pct": 65},
        {"name": "Food",          "total":  900.00, "pct": 49},
        {"name": "Entertainment", "total":  649.00, "pct": 35},
        {"name": "Health",        "total":  450.00, "pct": 24},
        {"name": "Other",         "total":  200.00, "pct": 11},
        {"name": "Transport",     "total":  150.00, "pct":  8},
    ]
    return render_template("profile.html", stats=stats, recent_expenses=recent_expenses, categories=categories)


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
