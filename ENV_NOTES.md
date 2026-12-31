# Financial Performance and BI Platform

A web app where a small business owner signs in, uploads their transactions as a CSV or Excel file, and sees revenue, expenses, profitability, cash flow, forecasts and plain language insights as live charts.

## How to work with me (Samarth)

- Work one phase at a time (see "Build phases"). Do not start the next phase until I say so.
- Before writing code for a phase, show me a short plan: files you will create or change and why.
- After writing code, explain every new file: what it is for, then walk through it line by line in plain language. I want to understand all of it, not just run it.
- Never introduce a tool or library without saying what it is, what it does here, and a tiny example.
- Keep things simple. No extra libraries unless they clearly earn their place; ask first.
- At the end of each phase, tell me exactly how to run and test it, and suggest a git commit message.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React + Vite | Pages built from reusable components; Vite runs the dev server |
| Styling | Tailwind CSS | Utility classes in the markup, dark theme |
| Charts | Recharts | Line, bar and area charts from JSON arrays |
| Routing | React Router | URL to page mapping |
| Shared state | React Context | Global date range and logged in user |
| Icons | lucide-react | Sidebar and button icons |
| Backend | Python 3.12+, FastAPI, Uvicorn | API endpoints and business logic |
| Validation | Pydantic | Checks request and response shapes |
| Database | MySQL 8.0 (staying on this version for the whole project) | Stores users, sessions, transactions |
| DB access | SQLAlchemy 2.x + PyMySQL (+ cryptography) | Python models for tables; PyMySQL is the MySQL driver |
| Migrations | Alembic | Versioned changes to the database schema |
| Data work | Pandas, NumPy, openpyxl | Parse uploads, compute metrics; openpyxl reads .xlsx |
| Forecasting | statsmodels | Time series forecast (later phase) |
| Passwords | argon2-cffi | One way password hashing |
| Email check | email-validator | Rejects badly formed email addresses |
| Tests | pytest, httpx2 | Backend tests, especially metric math. They run on a separate `finance_test_db` |

Connection string format: `mysql+pymysql://USER:PASSWORD@localhost:3306/finance_db?charset=utf8mb4`
Secrets live in `backend/.env` (never committed). Provide `backend/.env.example`.

## Folder structure

```
financial-platform/
  CLAUDE.md
  backend/
    app/
      main.py            # FastAPI app, routers, CORS
      config.py          # reads .env
      db.py              # engine, session, Base
      models.py          # SQLAlchemy tables
      schemas.py         # Pydantic models
      deps.py            # get_db, get_current_user
      routers/           # auth.py, transactions.py, imports.py, metrics.py, insights.py, forecast.py
      services/          # metrics.py, insights.py, forecast.py, importer.py, date_ranges.py
    alembic/
    tests/
    requirements.txt
    .env.example
  frontend/
    src/
      api/               # fetch helpers (one file per area)
      context/           # AuthContext.jsx, DateRangeContext.jsx
      components/        # Sidebar, KpiCard, DateRangePicker, charts, TransactionsTable
      layouts/           # DashboardLayout.jsx (sidebar + header + outlet)
      pages/             # Login, Register, Home, Profitability, RevenueExpenses, CashFlow, Forecasting, Import
      App.jsx, main.jsx
  sample_data/
    transactions_sample.csv
```

## Data model (MySQL)

All money columns are `DECIMAL(12,2)`, never FLOAT. Tables use `utf8mb4`.

**users**: id (INT AUTO_INCREMENT PK), full_name, email (UNIQUE), password_hash, created_at

**sessions**: id, user_id (FK), token_hash (UNIQUE, store a SHA256 of the token, not the token), created_at, expires_at

**imports**: id, user_id (FK), filename, row_count, created_at. Lets a user see and undo an upload.

**transactions**: id, user_id (FK), import_id (FK, nullable), txn_date (DATE), description, category, type (ENUM 'income','expense'), amount (DECIMAL, always positive), created_at.
Indexes: (user_id, txn_date), (user_id, type, txn_date).

Rules:
- Every query that touches financial data filters by the current user's id. A user must never see another user's data. Add a test for this.
- Category `COGS` (cost of goods sold) is reserved: it is the direct cost of what was sold, used for gross profit.
- Capacity: must handle at least 20,000 transactions per year for a single business, including uploading a full year in one file.

## CSV / Excel upload

Accepted: `.csv` and `.xlsx`. Required columns (case insensitive): `date, description, category, type, amount`.
Flow: upload, backend parses with Pandas, validates every row, returns a preview (first 20 rows + list of row errors), user confirms, rows are saved with an `import_id`.
Validation: date parses, type is income or expense, amount is a positive number, no empty category. Report errors by row number instead of failing silently. Skip exact duplicates (same user, date, description, type, amount).

## Date ranges

One shared selector on every dashboard page; every chart and range based card follows it.

| Key | Meaning |
|---|---|
| `last_7_days` | today and the 6 days before |
| `last_30_days` | "Past month" |
| `current_month` | 1st of this month to today |
| `last_12_months` | "Past year" |

Range logic lives in one backend function `services/date_ranges.py` so every endpoint agrees. Daily buckets for 7 and 30 days, daily for current month, monthly for 12 months.

## API (all under `/api`, JSON, session cookie auth)

Auth: `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`
Session cookie: HttpOnly, SameSite=Lax, Secure in production, 7 day expiry.

Data:
- `POST /imports/preview` (file) and `POST /imports/confirm`, `GET /imports`, `DELETE /imports/{id}`
- `GET /transactions/recent?limit=5`
- `GET /metrics/summary?range=` returns previous month revenue, current month revenue, total expenses (range), net cash flow (range)
- `GET /metrics/timeseries?range=` returns `[{period, revenue, expenses}]`
- `GET /metrics/profitability?range=` gross profit, net profit, margins, revenue by category, profit over time
- `GET /metrics/revenue-expenses?range=` totals, expense by category, period over period change
- `GET /metrics/cash-flow?range=` inflow, outflow, net, running balance over time
- `GET /forecast?months=3` projected revenue and expenses with actuals for comparison
- `GET /insights?range=` list of `{severity, title, message}`

Formulas:
- Revenue = sum of income. Expenses = sum of expense.
- Gross profit = revenue minus COGS. Net profit = revenue minus all expenses.
- Margin % = profit / revenue * 100 (return null when revenue is 0).
- Net cash flow = inflows minus outflows in the range. Running balance = cumulative net by period.

## Frontend rules

- Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so the cookie works without CORS headaches.
- Routes: `/login`, `/register`, `/dashboard` (Home), `/dashboard/profitability`, `/dashboard/revenue-expenses`, `/dashboard/cash-flow`, `/dashboard/forecasting`, `/dashboard/import`.
- All `/dashboard/*` routes are protected: not logged in means redirect to `/login`.
- `DashboardLayout` keeps the sidebar and date picker on every page. Sidebar links reach every page from every page. Do not override the browser Back button.
- Charts refetch when the date range changes and after a successful import, so visuals always match the data.
- Show loading and empty states ("No data yet, upload a file") instead of blank charts.

## Insights (rule based, no LLM)

Python functions in `services/insights.py`, each compares the selected range to the previous equal length range:
- Expenses growing faster than revenue
- Net margin dropped
- Cash outflow greater than inflow
- Revenue down for 3 periods in a row
- One expense category above 40% of total expenses
- Best and worst performing revenue category
Each returns severity (`good`, `warning`, `critical`), a title and a one sentence message.

## Build phases

1. **Setup**: folders, backend venv, requirements, FastAPI hello endpoint, MySQL database `finance_db` and a dedicated MySQL user, `.env`, git init with `.gitignore`.
2. **Database**: SQLAlchemy models, Alembic setup, first migration, verify tables in MySQL.
3. **Auth backend**: register, login, logout, me, Argon2, sessions table, `get_current_user` dependency, pytest tests.
4. **Import**: sample CSV with about 12 months of realistic small business data, preview and confirm endpoints, validation, tests.
5. **Frontend foundation**: Vite + React + Tailwind + Router, AuthContext, Login and Register pages, protected routes, DashboardLayout with sidebar, DateRangeContext and picker.
6. **Home dashboard**: summary, timeseries and recent transactions endpoints; KPI cards, revenue vs expenses line chart, recent transactions table; Import page.
7. **Analytics pages**: profitability, revenue and expenses, cash flow endpoints and pages.
8. **Insights**: rule engine plus insights panel on Home and relevant pages.
9. **Forecasting**: statsmodels forecast (needs at least 6 months of data, otherwise show a message), actual vs projected chart.
10. **Polish and deploy**: error handling, tests for metric math and data isolation, README, deployment.

## Current status

Phase: 3 (Auth backend) built and tested. Next: 4 (Import)