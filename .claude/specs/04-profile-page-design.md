# Spec: Profile Page Design

## Overview

Implement the profile page (`/profile`) so logged-in users can view their account information and a summary of their expense tracking activity. This step displays the user's name, email, and account creation date, along with a summary card showing total expenses, number of transactions, and average spending per category. This foundation prepares for later features like editing profile information and detailed expense management.

## Depends on

- **Step 2: Registration** — requires users to exist in the database
- **Step 3: Login and Logout** — users must be authenticated to access the profile page

## Routes

- `GET /profile` — Display the authenticated user's profile page (logged-in only)

## Database changes

No new tables or columns needed. Uses existing `users` and `expenses` tables:
- `users`: id, name, email, created_at
- `expenses`: user_id, amount, category, date, description

## Templates

- **Create:** `templates/profile.html` — User profile page with account info, expense summary, and recent transactions
- **Modify:** None (existing templates remain unchanged)

## Files to change

- `app.py` — Update `/profile` route to fetch user data, calculate expense summaries, and render the profile template (currently returns a stub string)

## Files to create

- `templates/profile.html` — New profile page template

## New dependencies

No new dependencies.

## Rules for implementation

- Use **parameterized queries only** — never interpolate user input into SQL
- The `/profile` route must:
  - Check if user is logged in; redirect to `/login` if not
  - Fetch current user data from `users` table
  - Calculate total expenses (SUM of all expenses for this user)
  - Calculate count of transactions (COUNT of all expenses for this user)
  - Fetch the 5 most recent expenses for this user (ordered by date DESC)
- CSS must use variables from `style.css` `:root` — never hardcode colors
- The template must extend `base.html`
- Profile page layout:
  - **Account Info Card**: Display user's name, email, and account creation date (formatted as "Joined [Month] [Year]")
  - **Expense Summary Card**: Show total expenses (₹ currency), number of transactions, and average per category (if any expenses exist)
  - **Recent Transactions Section**: List the 5 most recent expenses with category, amount, date, and description (in a table or card list)
  - If no expenses exist, show a friendly message encouraging the user to add their first expense
- All amounts must be formatted with ₹ symbol and 2 decimal places
- Dates must be formatted consistently (e.g., "6 Jun 2026")
- Profile page must be responsive (work on mobile, tablet, desktop)
- Navigation in `base.html` already shows the logged-in user's first name — the profile page reinforces this identity

## Definition of done

- [ ] GET `/profile` requires authentication (redirects to `/login` if not logged in)
- [ ] Profile page displays user's full name in a header or card
- [ ] Profile page displays user's email address
- [ ] Profile page displays account creation date (formatted as "Joined [Month] [Year]")
- [ ] Profile page displays total expenses (sum of all user's expenses in ₹)
- [ ] Profile page displays count of total transactions
- [ ] Profile page shows average expense per category (if expenses exist)
- [ ] Profile page lists the 5 most recent expenses with category, amount, date, and description
- [ ] If user has no expenses, a friendly message is shown (e.g., "No expenses yet. Start tracking!")
- [ ] All amounts are formatted with ₹ symbol and exactly 2 decimal places
- [ ] All dates are consistently formatted (e.g., "15 Jun 2026")
- [ ] Profile page extends `base.html` and matches the design system
- [ ] CSS uses variables from `style.css` — no hardcoded colors
- [ ] Profile page is responsive and works on mobile (600px), tablet (900px), and desktop
- [ ] Demo user (demo@spendly.com) can log in and view a populated profile with sample expenses
- [ ] Navigation bar correctly shows logged-in user's first name
- [ ] Page styling matches the rest of the Spendly app (color palette, fonts, spacing)
