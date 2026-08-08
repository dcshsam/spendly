# Spec: Date Filter for Profile Page

## Overview
Step 6 adds a date range filter to the `/profile` page so a user can narrow
the summary stats, transaction history, and category breakdown to a specific
period (e.g. "this month", "last 30 days", or a custom range) instead of
always seeing their entire expense history. The filter is expressed as query
parameters on the existing `GET /profile` route, so filtered views are
shareable/bookmarkable via URL and require no JavaScript.

## Depends on
- Step 1: Database setup (`expenses.date` column exists)
- Step 3: Login / Logout (`session["user_id"]` is set on login)
- Step 5: Backend profile page (`database/queries.py` query helpers and the
  DB-wired `/profile` route already exist — this step extends them)

## Routes
No new routes. The existing `GET /profile` route is modified to accept two
optional query parameters:
- `GET /profile?start=YYYY-MM-DD&end=YYYY-MM-DD` — logged-in — filters all
  three dynamic sections to expenses with `date` between `start` and `end`
  inclusive. Either parameter may be omitted for an open-ended range. With
  no parameters, behavior is unchanged (full history).

## Database changes
No database changes. `expenses.date` is already stored as `TEXT` in
`YYYY-MM-DD` format, which sorts and compares correctly with SQL `BETWEEN`.

## Templates
- **Modify**: `templates/profile.html`
  - Add a date filter form (`GET`, two `<input type="date">` fields named
    `start` and `end`, a submit button) above the transaction history
    section, pre-filled with the current `start`/`end` query values.
  - Add a "Clear filter" link (plain `<a href="/profile">`) shown only when
    a filter is active.
  - No structural changes to the stats, transaction, or category sections —
    they keep rendering whatever data the view passes in.

## Files to change
- `app.py` — read `start`/`end` from `request.args` in the `profile()` view
  and pass them through to the query helpers
- `database/queries.py` — add optional `date_from`/`date_to` parameters to
  `get_summary_stats`, `get_recent_transactions`, and `get_category_breakdown`
  (`get_user_by_id` is unaffected — it doesn't touch expenses)
- `templates/profile.html` — add the filter form and clear-filter link
- `static/css/profile.css` — style the filter bar using existing CSS
  variables (spacing, radius, border tokens already defined in `style.css`)

## Files to create
No new files.

## New dependencies
No new dependencies. Use the native `<input type="date">` element — no
JS date-picker library.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` only via `get_db()`
- Parameterised queries only — never string-format values into SQL
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Currency must always display as ₹ — never £ or $
- With no `start`/`end` query params, `/profile` must behave exactly as it
  does today (unfiltered)
- `end` is inclusive — an expense dated exactly `end` must be included
- If only `start` or only `end` is supplied, treat the range as open-ended
  on the missing side
- Malformed or invalid date strings (wrong format, non-existent date) must
  be ignored — fall back to unfiltered rather than raising an exception or
  returning a 500
- `pct` values in category breakdown must still sum to 100 for the filtered
  set, using the same largest-category rounding-remainder rule as Step 5
- If the filtered range has no matching expenses, summary stats return
  zeros and lists return empty — same no-data contract as Step 5

## Definition of done
- [ ] Visiting `/profile` with no query params shows the full unfiltered
      history, identical to current behavior
- [ ] Visiting `/profile?start=2026-06-05&end=2026-06-11` for the seed user
      shows only the 4 expenses dated in that inclusive range (Bills, Health,
      Entertainment, Shopping — total ₹4,149) and recalculates total spent,
      transaction count, and top category (Shopping) for just those 4
- [ ] Visiting `/profile?start=2026-06-15` (no `end`) shows only expenses on
      or after that date
- [ ] Visiting `/profile?end=2026-06-05` (no `start`) shows only expenses on
      or before that date
- [ ] Category breakdown percentages for a filtered range still sum to 100%
- [ ] Visiting `/profile?start=2099-01-01&end=2099-01-02` (no matches) shows
      ₹0 total spent, 0 transactions, and an empty category breakdown — no
      errors
- [ ] Visiting `/profile?start=not-a-date` does not raise an error and falls
      back to showing unfiltered data
- [ ] The date inputs on the page are pre-filled with the active `start`/
      `end` values after filtering
- [ ] "Clear filter" link is visible only when a filter is active and
      returns to the unfiltered view
