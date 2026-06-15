 # CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Spendly** — a personal expense tracker targeting the Indian market (₹ currency). This is an educational/tutorial Flask project built incrementally; many routes are stubs that will be implemented in future steps.

## Development Commands

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Run the dev server (port 5001)
python app.py

# Run tests
pytest
pytest tests/test_specific.py  # single test file
```

## Architecture

Single-file Flask app (`app.py`) with Jinja2 server-side rendering — no API-only endpoints, no frontend build step.

**Routing in `app.py`**:
- `/` — Landing page (fully implemented)
- `/register`, `/login` — Auth pages (HTML forms exist; logic not yet implemented)
- `/terms`, `/privacy` — Legal pages (fully implemented)
- `/logout`, `/profile`, `/expenses/*` — Placeholder routes (return stub strings, to be implemented incrementally)

**Templates** (`templates/`): All pages extend `base.html`. Landing page uses inline JS for the YouTube modal.

**Static assets** (`static/`):
- `css/style.css` — Global styles with CSS variables (paper/ink color palette)
- `css/landing.css` — Hero/feature-section specific styles
- `js/main.js` — Minimal; modal interaction lives inline in `landing.html`

**Database** (`database/db.py`): SQLite stub — `get_db()`, `init_db()`, `seed_db()` functions are scaffolded but not yet implemented. DB file is `expense_tracker.db` (gitignored). No ORM; raw SQL expected.

## Stack

- **Backend**: Python 3, Flask 3.1, Werkzeug
- **Frontend**: Vanilla JS, custom CSS (no frameworks), Google Fonts (DM Serif Display / DM Sans)
- **Database**: SQLite (via Python's `sqlite3`)
- **Testing**: pytest + pytest-flask
- **Auth**: Not yet implemented; will use Flask sessions + SQLite

## Key Conventions

- CSS variables defined in `:root` in `style.css` — use these rather than hardcoded colors.
- Responsive breakpoints: 600px (mobile) and 900px (tablet).
- All HTML templates extend `templates/base.html`.
- The app runs on **port 5001** (not the Flask default 5000).
