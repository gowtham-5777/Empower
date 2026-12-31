# EMPOWER

A portfolio marketplace for short-term work in **Hyderabad, Chennai, Bangalore, Delhi and Mumbai**. Browse jobs without an account, then try the worker, household employer, organization or admin experience from `/login`.

**Sandbox only · Non-custodial.** EMPOWER simulates escrow accounting. It does not collect, hold, release or settle real money. Demo users share accounts, including an administrator who can review documents and change records. Use fictional data and synthetic proofs only.

## Architecture

```mermaid
flowchart LR
  B[Browser] --> V[React 18 + Router + TanStack Query]
  V -->|Home only| G[Lazy Three.js scene or SVG fallback]
  V -->|Relative /api| P[Vite proxy locally or Vercel rewrite]
  P --> F[FastAPI + SQLAlchemy on Render]
  F -->|Pooled runtime| D[(Neon PostgreSQL)]
  A[Alembic] -->|Direct connection| D
  F --> S[Local proof directory]
  F --> T[Simulator or Razorpay Test Mode]
```

The diagram shows the deployment configuration. Local development can use SQLite. Deployment and browser checks on the hosted domains remain separate steps.

## What to explore

- **Discovery.** Five cities, 40 localities, 20 curated categories and Other / Custom Task. `/` uses aggregate counts from `GET /api/public/overview`. Select a city to filter the preview. `/jobs` supports keywords, city, category and pagination. The demo seed starts with 18 open postings and one filled posting. Counts represent postings, not seats. Completed engagements count all completed contracts in the connected database.
- **One identity, two workspaces.** Worker and employer profiles have separate onboarding and server-side permission checks. Workers can browse ranked matches, apply and withdraw. Individuals can post up to five vacancies. Organizations can run bulk campaigns and batch decisions. The API blocks self-applications.
- **Hiring under concurrency.** PostgreSQL acceptance locks the parent job with `SELECT FOR UPDATE`, reloads application states, checks remaining seats, increments capacity and creates individual agreements in one transaction. A database constraint bounds filled seats. SQLite does not exercise PostgreSQL row locking. No concurrent-load benchmark was run.
- **Work and payments.** Acceptance snapshots minimum pay per period. Both parties sign before funding. Sandbox checkout uses a simulator by default. Optional Razorpay test keys enable test orders and signature verification. The fee is 6% below ₹1,000, 5% below ₹5,000, 4% below ₹20,000 and 3% thereafter. Decimal amounts round half-up to paise. Funding and settlement post balanced debits and credits with unique event keys. Worker completion and employer release unlock mutual reviews. Participants can message each other in job-scoped threads.
- **Operations.** Administrators review verification submissions, moderate users and jobs, inspect KPIs and resolve disputes by release, partial split or refund. Dispute resolution records an audit entry. The demo starts with two pending renewals and one disputed ₹1,001 agreement.
- **Controls.** Argon2 password hashes, signed HttpOnly SameSite=Lax session cookies with Secure in production, token-version revocation on logout, explicit origin checks for writes, one CORS origin, route-level rate limits, role and ownership checks. Proof files use local storage with a 5 MB size limit and type/signature checks. Mee Seva assistance is a roadmap item.

## Run locally

Use Python 3.12, Node.js with npm, and two terminals. Commands assume a fresh clone and PowerShell. On macOS or Linux use `python3.12 -m venv .venv` and `source .venv/bin/activate`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `JWT_SECRET_KEY` in the root `.env` to the generated value. For a local demo, confirm `ENVIRONMENT=development`, `FRONTEND_URL=http://localhost:5173` and **both** `DATABASE_URL` and `DIRECT_DATABASE_URL` set to `sqlite:///./empower.db`. Leave Razorpay variables empty. Check shell overrides before migrating. Existing database settings can point to a remote instance.

```powershell
cd backend
python -m alembic upgrade head
python -m app.db.seed --demo
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In the second terminal from the repository root run the following.

```powershell
cd frontend
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173) using that exact origin. Set VITE_ENABLE_DEMO_LOGIN=true in frontend/.env.local for local development only and restart Vite. Keep it false for production builds. The login demo buttons use the seeded identities without embedding passwords in JavaScript. Seeding again preserves existing users and decisions. Use a fresh database to restart the walkthrough.

## Verification

From `backend/` with the virtual environment active run `python -m pytest -q --tb=short -p no:cacheprovider`. From `frontend/` run `npx playwright install chromium`, `npm run test:e2e` and `npm audit`. The browser suite builds the app and starts its own preview and SQLite API on loopback ports 4175 and 8175. Leave both ports free.

Sprint 5 passed 92 backend tests and 4 Chromium journeys with zero failures. PostgreSQL 17.12 migration and drift checks passed. The production build passed and npm audit reported zero vulnerabilities.

See [Sprint 5 results](docs/SPRINT_5_VERIFICATION.md) and the [deployment guide](docs/DEPLOYMENT_GUIDE.md).
