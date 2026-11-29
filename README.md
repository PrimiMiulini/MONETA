# MONETA

**Take Control of Your Money.**

MONETA is a personal finance tracker for people who keep money in several places at once: a bank account,
a cash wallet, an e-wallet, a savings account. Record income and expenses against each account and MONETA
shows what you have, where it went, and how each month compares, in Indonesian Rupiah.

![Dashboard, light mode](docs/screenshots/dashboard-light.png)

| Dark mode | Reports | Mobile |
|---|---|---|
| ![Dashboard, dark mode](docs/screenshots/dashboard-dark.png) | ![Reports](docs/screenshots/reports-dark.png) | ![Mobile dashboard](docs/screenshots/dashboard-mobile.png) |

| Budget templates (Bahasa Indonesia) | Budget for the month |
|---|---|
| ![Budget templates](docs/screenshots/budget-templates.png) | ![Budget summary](docs/screenshots/budget.png) |

<sub>Screenshots of the running app with data from `flask seed-demo`.</sub>

## Features

- Register and log in; sessions use an HttpOnly cookie with CSRF protection and real server-side logout
- Accounts (bank, cash, e-wallet, savings) with live balances
- Income and expense transactions with filters by month, type, account and category, plus pagination
- Default categories plus your own private ones
- Dashboard: total liquid assets and how they split across accounts, monthly income/expenses/net cash flow,
  six-month trend, spending by category
- Reports: 6 or 12 month cash flow with a data table, category breakdown for any month
- **Budget templates**: split income with 50/30/20, 60/20/20, 70/20/10, 80/20 (pay yourself first),
  40/30/20/10 (common in Indonesian money advice), 6 Jars, or a fully custom split; choose which spending
  categories count toward each pot and track each month against it
- **English and Bahasa Indonesia**, switchable anywhere; default categories are translated too
- Light and dark mode (or follow the device), saved per browser
- Responsive from phone to desktop

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | Vue 3, Vite, Vue Router, Axios, Tailwind CSS 4, Chart.js + vue-chartjs, Lucide icons |
| Backend | Python, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-JWT-Extended, Flask-Cors, PyMySQL |
| Database | MySQL 8 (`utf8mb4` / `utf8mb4_unicode_ci`) |
| Testing | pytest (102 tests), Postman collection (33 requests) |

## Architecture

```mermaid
flowchart LR
    B[Browser<br/>Vue 3 SPA] -- "/api/* (same origin)" --> V[Vite dev server<br/>:5173]
    V -- proxy --> F[Flask API<br/>:5000]
    F --> R[Routes<br/>auth, accounts, categories,<br/>transactions, dashboard]
    R --> S[finance_service<br/>Decimal calculations]
    R --> M[SQLAlchemy models]
    S --> M
    M --> D[(MySQL<br/>moneta_db)]
```

The browser only ever talks to its own origin. In development Vite forwards `/api` to Flask, so the
HttpOnly auth cookie and `SameSite=Lax` work without cross-site cookie problems. In production the same
setup is done by a reverse proxy (for example Nginx serving `frontend/dist` and proxying `/api`).

```
MONETA/
├── backend/
│   ├── app/
│   │   ├── models/          User, Account, Category, Transaction, BudgetPlan/Bucket, RevokedToken
│   │   ├── routes/          health, auth, accounts, categories, transactions, dashboard, budget
│   │   ├── services/        finance_service.py (balances, totals, breakdowns, trends)
│   │   ├── utils/           validators.py, responses.py
│   │   ├── cli.py           seed-categories, seed-demo, cleanup-revoked-tokens
│   │   └── jwt_callbacks.py
│   ├── migrations/          Alembic migrations
│   ├── tests/               pytest suite
│   ├── config.py, run.py, requirements.txt, .env.example
├── frontend/
│   └── src/  views/, components/, layouts/, services/, composables/, router/, utils/,
│             i18n/ (en, id), budget/ (templates)
├── postman/MONETA.postman_collection.json
└── docs/API.md
```

## Setup on Windows

You need **Python 3.10+**, **Node.js 20.19+ (22 LTS recommended)** and **MySQL 8** (Laragon, XAMPP's MariaDB
or the MySQL installer all work).

### 1. Database

In DBeaver (or any MySQL client), logged in as root:

```sql
CREATE DATABASE moneta_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'moneta_user'@'localhost' IDENTIFIED BY '<choose a password>';
GRANT ALL PRIVILEGES ON moneta_db.* TO 'moneta_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"   # run twice: SECRET_KEY and JWT_SECRET_KEY
```

Fill in `.env` (see the table below), then:

```powershell
flask db upgrade          # create the tables
flask seed-categories     # default income/expense categories
flask run                 # http://127.0.0.1:5000/api/health
```

Optional sample data (asks for a password, never stored in code):

```powershell
flask seed-demo --email demo@moneta.local
```

### 3. Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev               # http://localhost:5173
```

### Environment variables (`backend/.env`)

| Variable | Example | Notes |
|---|---|---|
| `FLASK_APP` | `run.py` | |
| `FLASK_DEBUG` | `1` | `0` outside development |
| `APP_ENV` | `development` | `development`, `testing` or `production` |
| `SECRET_KEY` | random 64 hex chars | required; the app refuses placeholders |
| `JWT_SECRET_KEY` | random 64 hex chars | required; different from `SECRET_KEY` |
| `JWT_ACCESS_TOKEN_EXPIRES_MINUTES` | `30` | session length |
| `DB_HOST` / `DB_PORT` / `DB_NAME` | `localhost` / `3306` / `moneta_db` | |
| `DB_USER` / `DB_PASSWORD` | `moneta_user` / … | special characters in the password are fine |
| `CORS_ORIGINS` | `http://localhost:5173` | comma-separated |

`.env` is git-ignored. Only `.env.example` with placeholders is committed.

## Commands

| Where | Command | What it does |
|---|---|---|
| backend | `python -m pytest` | run the test suite (in-memory SQLite, never touches MySQL) |
| backend | `flask db migrate -m "..."` then `flask db upgrade` | change the schema |
| backend | `flask seed-categories` | add missing default categories (safe to repeat) |
| backend | `flask seed-demo --email EMAIL` | create a demo user with 6 months of data |
| backend | `flask cleanup-revoked-tokens` | delete blocklist rows for tokens that have expired anyway |
| frontend | `npm run dev` / `npm run build` | dev server / production build into `dist/` |

API testing: import `postman/MONETA.postman_collection.json` into Postman and run it top to bottom. Login
stores the CSRF token automatically. Full endpoint reference: [docs/API.md](docs/API.md).

## Deploying to Vercel

`vercel.json` deploys both apps as one project with [Vercel Services](https://vercel.com/docs/services):
`/api/*` goes to the Flask service (it receives the full `/api/...` path), everything else to the Vue build,
with unknown paths falling back to `index.html` for client-side routes. Frontend and API share one domain,
so the auth cookie works exactly as in development.

1. Create a MySQL-compatible database reachable from the internet, for example TiDB Cloud Starter
   (free tier). Create the `moneta_db` database there.
2. From your machine, point the session at it and create the schema:
   ```powershell
   $env:DB_HOST="<host>"; $env:DB_PORT="4000"; $env:DB_USER="<user>"; $env:DB_PASSWORD="<password>"; $env:DB_SSL="true"
   flask db upgrade
   flask seed-categories
   ```
3. In Vercel, import the repo with the **Services** preset and set these environment variables:
   `APP_ENV=production`, `FLASK_DEBUG=0`, new `SECRET_KEY` and `JWT_SECRET_KEY`, `DB_HOST`, `DB_PORT`,
   `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSL=true`.
4. Set the function region close to the database (Project Settings → Functions).

## How the money works

- Money is `DECIMAL(15,2)` in MySQL and `Decimal` in Python, never float. The API sends amounts as strings
  (`"1500000.00"`); the frontend sums them in integer cents.
- **Current balance = opening balance + all income − all expenses** of that account. Balances are calculated
  from transactions every time, never stored, so editing or deleting a transaction can't leave a stale or
  double-counted balance.
- **Total liquid assets** = sum of all account balances.
- Dashboard income, expenses and net cash flow only count transactions inside the selected period.
- **Budget pots** split an income base (a planned monthly income, or the income recorded that month) by
  percentage. Spending pots compare allocations with real expenses in their categories; saving pots are
  targets compared with what's left after expenses.
- **Transfers between accounts are not in the MVP.** Recording one as an expense plus an income would inflate
  both totals, so the app doesn't pretend to support it.

## Security

What is in place:

- Passwords hashed with Werkzeug (scrypt); never stored or logged in plain text
- JWT in an **HttpOnly, SameSite=Lax** cookie, scoped to `/api/`; JavaScript can't read it
- **CSRF protection** (double-submit token) on every POST/PUT/PATCH/DELETE
- **Server-side logout**: the token's `jti` goes into a blocklist that every request checks
- Ownership from the token only; every query filters by the logged-in user, and other users' records return 404
- Allow-listed input fields (no mass assignment), server-side validation on everything, ORM-parameterized queries
- Generic error messages to clients; details only in server logs. The app refuses to start with missing or
  placeholder secrets
- CORS restricted to the configured frontend origin; request bodies capped at 1 MB
- Login gives the same answer for unknown email and wrong password, with equal timing

Known limitations:

- **No rate limiting** on login/register yet. Slow password hashing slows brute force but doesn't stop it.
  Add Flask-Limiter (or limit at the reverse proxy) before exposing the app publicly.
- **HttpOnly doesn't make XSS harmless.** Injected script can't steal the token but can still call the API
  while the page is open. Vue escapes output by default and the app never uses `v-html`; keep it that way and
  add a Content-Security-Policy in production.
- **No refresh tokens**: users log in again after 30 minutes.
- Registration reveals whether an email is already registered (409), a common UX trade-off.
- `JWT_COOKIE_SECURE` is off in development. Production must run over **HTTPS** (`ProductionConfig` turns it on).
- No email verification, password reset or account deletion yet.

## Roadmap

Transfers between accounts, budgets per category, recurring transactions, CSV export, refresh tokens,
rate limiting.
