# MONETA API Reference

Base URL (development): `http://127.0.0.1:5000/api`
Through the Vite dev server the frontend calls the same API at `/api` (proxied).

## Conventions

**Response shape** — every endpoint returns one of:

```json
{ "success": true, "data": { ... }, "message": "optional" }
{ "success": false, "error": { "code": "VALIDATION_ERROR", "message": "...", "details": { "field": "reason" } } }
```

**Money** is sent and returned as a **string** with two decimals (`"1500000.00"`), so no precision is lost
in JSON. Requests may send money as a string or a number; at most 2 decimal places.

**Dates** are `YYYY-MM-DD`; months are `YYYY-MM`. Timestamps (`created_at`, `updated_at`) are UTC ISO 8601 with `Z`.

**Authentication** — `POST /auth/login` sets two cookies:

| Cookie | HttpOnly | Purpose |
|---|---|---|
| `access_token_cookie` | yes | The JWT. Sent automatically by the browser to `/api/*`. |
| `csrf_access_token` | no | Must be copied into the `X-CSRF-TOKEN` header on every `POST`, `PUT`, `PATCH`, `DELETE`. |

**Ownership** — the user is always taken from the token. A `user_id` in a request body is ignored.
Resources of other users respond `404` (not `403`) so their existence is not revealed.

## Status codes

| Code | Meaning |
|---|---|
| 200 / 201 | OK / created |
| 400 | Body is not a JSON object |
| 401 | `AUTHENTICATION_REQUIRED`, `INVALID_TOKEN`, `TOKEN_EXPIRED`, `TOKEN_REVOKED`, `CSRF_FAILED`, `INVALID_CREDENTIALS` |
| 404 | Not found (or owned by another user) |
| 409 | Conflict: `EMAIL_ALREADY_REGISTERED`, `ACCOUNT_NAME_TAKEN`, `CATEGORY_EXISTS`, `ACCOUNT_HAS_TRANSACTIONS` |
| 422 | `VALIDATION_ERROR` with per-field `details` |
| 503 | `DATABASE_UNAVAILABLE` |

---

## Health

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | – | API is running |
| GET | `/health/db` | – | Database reachable (`SELECT 1`); in debug mode also shows DB name/charset/collation |

## Auth

| Method | Path | Auth | Body |
|---|---|---|---|
| POST | `/auth/register` | – | `{ "name", "email", "password" }` |
| POST | `/auth/login` | – | `{ "email", "password" }` |
| GET | `/auth/me` | cookie | – |
| POST | `/auth/logout` | cookie + CSRF | – |

Rules: name 2–100 chars; email normalized to lowercase and unique; password 8–128 chars with at least one
letter and one number. Login returns the same `INVALID_CREDENTIALS` error for an unknown email and a wrong
password. Logout stores the token's `jti` in `revoked_tokens`, so a copied token stops working immediately.

```json
// POST /auth/register  -> 201
{ "data": { "user": { "id": 1, "name": "Prama", "email": "prama@example.com", "created_at": "2026-11-28T18:55:00Z" } },
  "message": "Registration successful.", "success": true }
```

## Accounts

| Method | Path | Description |
|---|---|---|
| GET | `/accounts` | List own accounts with `current_balance` |
| POST | `/accounts` | Create: `account_name` (≤100), `account_type` (`bank`, `cash`, `e_wallet`, `savings`), `opening_balance` (≥ 0, default 0) |
| GET | `/accounts/<id>` | One account |
| PUT | `/accounts/<id>` | Partial update: send only the fields that change |
| DELETE | `/accounts/<id>` | `409 ACCOUNT_HAS_TRANSACTIONS` if transactions still use it |

```json
// GET /accounts -> 200
{ "data": { "accounts": [ { "id": 1, "account_name": "BCA", "account_type": "bank",
  "opening_balance": "1500000.00", "current_balance": "1475000.00",
  "created_at": "...", "updated_at": "..." } ] }, "success": true }
```

## Categories

| Method | Path | Description |
|---|---|---|
| GET | `/categories?type=income\|expense` | System categories (`is_system: true`) plus your own |
| POST | `/categories` | `{ "name" (≤50), "type" }` — rejected with 409 if it duplicates a visible category (case-insensitive) |

System categories are created with `flask seed-categories`.

## Transactions

| Method | Path | Description |
|---|---|---|
| GET | `/transactions` | Paginated list, newest first |
| POST | `/transactions` | Create |
| GET | `/transactions/<id>` | One transaction |
| PUT | `/transactions/<id>` | Partial update |
| DELETE | `/transactions/<id>` | Delete |

Body fields: `type` (`income`/`expense`), `amount` (> 0), `account_id`, `category_id`, `transaction_date`,
`description` (optional, ≤255). The account must be yours, the category must be yours or a system category,
and the category type must equal the transaction type. On update the final combination is validated.

List filters (all optional): `type`, `account_id`, `category_id`, `month=YYYY-MM`,
`start_date` / `end_date`, `page` (default 1), `per_page` (default 20, max 100).

```json
// POST /transactions
{ "type": "expense", "amount": "25000", "account_id": 1, "category_id": 7,
  "transaction_date": "2026-11-28", "description": "Makan siang" }
```

**Transfers between accounts are not part of the MVP.** Do not record them as income + expense,
because that inflates both totals.

## Budget

One budget plan per user: 1–8 pots whose percentages add up to exactly 100.

| Method | Path | Description |
|---|---|---|
| GET | `/budget` | The plan, or `null` |
| PUT | `/budget` | Create or replace the whole plan (one DB transaction) |
| DELETE | `/budget` | Remove the plan (transactions are untouched) |
| GET | `/budget/summary?month=YYYY-MM` | The plan compared with that month (default: current month, WIB) |

```json
// PUT /budget
{
  "template": "50_30_20",
  "monthly_income": null,
  "buckets": [
    { "name": "Needs",   "kind": "spend", "percentage": "50", "category_ids": [7, 9, 12] },
    { "name": "Wants",   "kind": "spend", "percentage": "30", "category_ids": [8, 11] },
    { "name": "Savings", "kind": "save",  "percentage": "20", "category_ids": [] }
  ]
}
```

Rules: `template` is a short label (`50_30_20`, `60_20_20`, `70_20_10`, `80_20`, `40_30_20_10`,
`six_jars`, `custom`); `monthly_income` is optional (> 0); bucket names are unique; `kind` is `spend` or
`save`; percentages are > 0, ≤ 100, at most 2 decimals, and must total exactly 100 (`33.33 + 33.33 + 33.34`
is fine). Only `spend` pots take categories; categories must be expense categories you can see, and each
can sit in only one pot. Errors use dotted keys such as `buckets.1.percentage`.

Summary calculation:

- **Income base** = `monthly_income` if set, otherwise income recorded in the month.
- **Allocated** = income base × percentage ÷ 100 (Decimal, rounded half-up to the cent).
- **Spend pots**: `spent` = that month's expenses in the pot's categories; `remaining` = allocated − spent
  (negative means over budget).
- **Save pots**: targets. Because transfers aren't in the MVP, savings progress is shown as `left_over`
  (recorded income − all expenses) against `save_target` (sum of save pots).
- `unassigned_expense` = spending in categories that aren't in any pot.

## Dashboard

Period parameters for `summary` and `categories`: `month=YYYY-MM` **or** `start_date` + `end_date`.
Default: the current month in WIB (UTC+7).

| Method | Path | Returns |
|---|---|---|
| GET | `/dashboard/summary` | `income`, `expense`, `net_cash_flow` for the period; `accounts` with `current_balance`; `total_liquid_assets` |
| GET | `/dashboard/categories?type=expense` | `total` and per-category `total` + `percentage`, largest first |
| GET | `/dashboard/monthly?months=6&end_month=YYYY-MM` | One row per month (max 24) incl. empty months |

### Calculation rules

- **Current balance** = `opening_balance + Σ income − Σ expense` over **all** of the account's transactions.
  Balances are derived, never stored, so edits and deletes are reflected immediately and nothing is double-counted.
- **Total liquid assets** = Σ current balances of all accounts (every account type in MONETA is liquid).
- **Period totals** only include transactions whose `transaction_date` falls inside the period.
- All arithmetic uses `Decimal`; percentages are rounded half-up to 2 decimals.
