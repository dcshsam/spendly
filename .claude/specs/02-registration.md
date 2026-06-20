# Spec: Registration

## Overview

Implement user registration so new users can create an account by providing a name, email, and password. The `/register` route currently only displays an empty form; this step adds backend logic to validate input, check for duplicate emails, hash the password, and insert the user into the database.

This feature is essential for onboarding users into Spendly and is a prerequisite for all future authenticated features (login, profile, expense tracking).

## Depends on

- **Step 1: Database Setup** — requires the `users` table with proper schema and constraints

## Routes

- `POST /register` — Accept and process registration form submission (public, no login required)

## Database changes

No new tables or columns — the `users` table from Step 1 is sufficient.

## Templates

- **Modify:** `templates/register.html` — No HTML changes needed; already includes a working form and error display block

## Files to change

- `app.py` — Add POST handler for `/register` alongside the existing GET handler

## Files to create

None.

## New dependencies

No new dependencies — `werkzeug.security.generate_password_hash` is already imported in `database/db.py` and available.

## Rules for implementation

- Use **parameterized queries only** — never interpolate user input into SQL
- Hash passwords with `werkzeug.security.generate_password_hash()` before storing
- Validate all inputs **on the server side**, not just the browser
- Password must be at least **8 characters** (reject shorter passwords)
- Email must be unique (UNIQUE constraint in database)
  - Catch `sqlite3.IntegrityError` when duplicate email is submitted
  - Display user-friendly error: "Email already in use"
- Name must not be empty
- On success: redirect to `/login` (use Flask's `redirect()`)
- On error: re-render `register.html` with `error` variable set to the error message
- Preserve user input in form fields using `request.form.get()` so user doesn't need to retype

## Definition of done

- [ ] GET `/register` displays the registration form
- [ ] POST `/register` accepts `name`, `email`, `password` from form
- [ ] Rejects empty name with error: "Name is required"
- [ ] Rejects invalid email format (type="email" in HTML helps but validate server-side too)
- [ ] Rejects password shorter than 8 characters with error: "Password must be at least 8 characters"
- [ ] Rejects duplicate email with error: "Email already in use"
- [ ] On success: hashes password, inserts user into database, redirects to `/login`
- [ ] On error: re-renders form with error message and preserved input values
- [ ] Demo user (demo@spendly.com) can still log in after implementation (existing seed data)
