from database.db import get_db
from datetime import datetime


def _get_connection():
    return get_db()


def _date_filter_clause(date_from, date_to):
    clause, params = "", []
    if date_from:
        clause += " AND date >= ?"
        params.append(date_from)
    if date_to:
        clause += " AND date <= ?"
        params.append(date_to)
    return clause, params


def get_user_by_id(user_id, conn=None):
    if conn is None:
        conn = _get_connection()
        should_close = True
    else:
        should_close = False

    user = conn.execute("SELECT name, email, created_at FROM users WHERE id = ?", (user_id,)).fetchone()

    if should_close:
        conn.close()

    if not user:
        return None

    created_at = user["created_at"]
    member_since = datetime.strptime(created_at[:10], "%Y-%m-%d").strftime("%B %Y")

    name = user["name"]
    initials = "".join(word[0].upper() for word in name.split())

    return {
        "name": user["name"],
        "email": user["email"],
        "member_since": member_since,
        "initials": initials,
    }


def get_summary_stats(user_id, date_from=None, date_to=None, conn=None):
    if conn is None:
        conn = _get_connection()
        should_close = True
    else:
        should_close = False

    clause, date_params = _date_filter_clause(date_from, date_to)
    params = (user_id, *date_params)

    total_row = conn.execute(
        f"SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE user_id = ?{clause}",
        params
    ).fetchone()
    total = total_row["total"]

    count_row = conn.execute(
        f"SELECT COUNT(*) AS count FROM expenses WHERE user_id = ?{clause}",
        params
    ).fetchone()
    count = count_row["count"]

    top_cat_row = conn.execute(
        f"SELECT category, SUM(amount) AS total FROM expenses WHERE user_id = ?{clause} GROUP BY category ORDER BY total DESC LIMIT 1",
        params
    ).fetchone()
    top_category = top_cat_row["category"] if top_cat_row else "—"

    if should_close:
        conn.close()

    return {
        "total_spent": f"₹{total:,.0f}",
        "transaction_count": count,
        "top_category": top_category,
    }


def get_recent_transactions(user_id, limit=10, date_from=None, date_to=None, conn=None):
    if conn is None:
        conn = _get_connection()
        should_close = True
    else:
        should_close = False

    clause, date_params = _date_filter_clause(date_from, date_to)

    rows = conn.execute(
        f"SELECT date, description, category, amount FROM expenses WHERE user_id = ?{clause} ORDER BY date DESC LIMIT ?",
        (user_id, *date_params, limit)
    ).fetchall()

    if should_close:
        conn.close()

    transactions = []
    for row in rows:
        date_obj = datetime.strptime(row["date"], "%Y-%m-%d")
        formatted_date = date_obj.strftime("%d %b %Y")
        transactions.append({
            "date": formatted_date,
            "description": row["description"],
            "category": row["category"],
            "amount": f"₹{row['amount']:,.0f}",
        })

    return transactions


def get_category_breakdown(user_id, date_from=None, date_to=None, conn=None):
    if conn is None:
        conn = _get_connection()
        should_close = True
    else:
        should_close = False

    clause, date_params = _date_filter_clause(date_from, date_to)

    rows = conn.execute(
        f"SELECT category, SUM(amount) AS total FROM expenses WHERE user_id = ?{clause} GROUP BY category ORDER BY total DESC",
        (user_id, *date_params)
    ).fetchall()

    if should_close:
        conn.close()

    if not rows:
        return []

    grand_total = sum(row["total"] for row in rows)
    categories = []

    for row in rows:
        pct = round(row["total"] / grand_total * 100)
        categories.append({
            "name": row["category"],
            "amount": f"₹{row['total']:,.0f}",
            "pct": pct,
        })

    pct_sum = sum(cat["pct"] for cat in categories)
    if pct_sum != 100 and categories:
        categories[0]["pct"] += 100 - pct_sum

    return categories
