# Spec: Login and Logout

## Overview

Implement user authentication so registered users can log in with their email and password, and then log out to end their session. The `/login` route currently only displays an empty form; this step adds backend logic to verify credentials against the database, establish a secure session, and implement session-based logout. The navigation must also be updated to show different links based on authentication state (logged-out users see "Sign in" and "Get started"; logged-in users see a dropdown with their name and a logout link).

This feature is essential for enabling authenticated access to future features (profile, expense tracking, and personal data management) and is a prerequisite for all subsequent steps.

## Depends on

- **Step 1: Database Setup** — requires the `users` table with password hashes
- **Step 2: Registration** — users must exist in the database before they can log in

## Routes

- `POST /login` — Accept and process login form submission (public, no login required)
- `GET /logout` — Destroy the session and redirect to landing page (logged-in only)

## Database changes

No new tables or columns — the `users` table from Step 1 is sufficient. No modifications to `expenses` table needed.

## Templates

- **Modify:** `templates/base.html` — Update navigation to:
  - Show "Sign in" and "Get started" links when user is not logged in
  - Show user's name and a dropdown/menu with a "Log out" link when user is logged in
- **Modify:** `templates/login.html` — No changes needed; already includes a working form with email/password fields and error display

## Files to change

- `app.py` — Add POST handler for `/login` alongside the existing GET handler; implement `/logout` route; add Flask session configuration (secret key); add a helper function to get the current logged-in user
- `templates/base.html` — Update navigation links to conditionally display based on login state

## Files to create

None.

## New dependencies

No new dependencies — Flask session support is built-in; `werkzeug.security.check_password_hash` is already available.

## Rules for implementation

- Use **parameterized queries only** — never interpolate user input into SQL
- Verify credentials using `werkzeug.security.check_password_hash()` to compare submitted password with stored hash
- On successful login:
  - Create a Flask session with `session['user_id']` (and optionally `session['user_email']` for display)
  - Redirect to `/profile` (or `/` if profile is not yet ready — confirm in implementation)
- On failed login (email not found or password incorrect):
  - Do NOT reveal which part failed; use a generic error: "Invalid email or password"
  - Re-render `login.html` with the error message
  - Preserve the email input field so user doesn't need to retype (use `request.form.get()`)
- For `/logout`:
  - Destroy the session with `session.clear()` or delete `session['user_id']`
  - Redirect to `/` (landing page)
- Implement a helper function `get_current_user()` that:
  - Returns the logged-in user's data (from database) if session exists, or None if not logged in
  - Can be called from route handlers and templates
- Update `templates/base.html` to use `get_current_user()` in the Jinja2 context:
  - When user is None: display "Sign in" and "Get started" nav links
  - When user is logged in: display user's name and a "Log out" link
  - Layout should remain responsive and match existing auth-section styles
- Set Flask app config with a secure secret key for sessions (use a generated random string or environment variable)
- All redirects should use Flask's `url_for()` helper

## Definition of done

- [ ] Flask app has session configuration with a secret key
- [ ] GET `/login` displays the login form
- [ ] POST `/login` accepts `email` and `password` from form
- [ ] Rejects empty email or password with error: "Invalid email or password"
- [ ] Rejects non-existent email with generic error: "Invalid email or password" (no "user not found" message)
- [ ] Rejects incorrect password with generic error: "Invalid email or password" (no "wrong password" message)
- [ ] On successful login: creates session, redirects to appropriate route (profile or landing)
- [ ] On error: re-renders login form with error message and preserved email field
- [ ] Demo user (demo@spendly.com / demo123) can successfully log in
- [ ] GET `/logout` clears session and redirects to `/`
- [ ] Navigation in base.html shows "Sign in" and "Get started" when not logged in
- [ ] Navigation in base.html shows logged-in user's name and "Log out" link when authenticated
- [ ] Logged-in user cannot see "Sign in" and "Get started" nav links
- [ ] Navigation is responsive and matches existing styling
- [ ] Logging out returns user to landing page and clears auth state (verify nav links change)
