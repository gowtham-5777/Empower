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
  F --> S[Private proof storage]
  F --> T[Simulator or Razorpay Test Mode]
```

The diagram shows the deployment configuration. Local development can use SQLite. Deployment and browser checks on the hosted domains remain separate steps.

## Production pilot listings

From `backend/` with the deployment environment configured, run these commands.

```sh
python -m alembic upgrade head
python -m app.db.seed --showcase
```

This seeds reference data and 15 labeled samples across five cities. Repeating the command refreshes dates without duplicating jobs. The internal publisher cannot sign in and samples cannot accept applications. Keep demo login disabled in production.

See `/pricing` for the sandbox fee schedule. Account security lives at `/settings/security`. Print signed agreements from Agreements. Rebuild the brand assets with `python frontend/build_brand.py` from the repository root with Pillow and Arial installed.

## Sprint 9 architecture

Alembic manages 21 tables. The Universal Platform Activity Stream stores append-only events alongside the separate privileged governance log. In **Activity & Audit**, search by actor or action, export filtered CSV, or open the **User 360° Inspector** for profiles, masked proofs, ledger totals and a paginated timeline.

- **Automated Hybrid KYC Engine** scores synthetic proofs for format, registry, image and selfie checks. It routes uncertain results to manual review. The sandbox does not establish real identity.
- **Start-Work OTP & Multi-Day Pro-Rata Execution Engine** supports arrival confirmation, daily attendance, employer verification, settlements, no-show handling and urgent safety reports. The legacy bodyless start route still allows work to start without verified arrival.
- **4-Dimension Behavioral Trust Tiers** combine worker reliability metrics with review history. Worker ratings cover punctuality, work quality, conduct and reliability. Employers have three rating dimensions. Lifecycle sweeps can run from the console or an external scheduler.

## What to explore

- **Discovery.** Five cities, 40 localities, 20 curated categories and Other / Custom Task. `/` uses aggregate counts from `GET /api/public/overview`. Select a city to filter the preview. `/jobs` supports keywords, city, category and pagination. The demo seed starts with 22 jobs and four engagements. Counts represent postings, not seats. Completed engagements count all completed contracts in the connected database.
- **One identity, two workspaces.** Worker and employer profiles have separate onboarding and server-side permission checks. Workers can browse ranked matches, apply and withdraw. Individuals can post up to five vacancies. Organizations can run bulk campaigns and batch decisions. The API blocks self-applications.
- **Hiring under concurrency.** PostgreSQL acceptance locks the parent job with `SELECT FOR UPDATE`, reloads application states, checks remaining seats, increments capacity and creates individual agreements in one transaction. A database constraint bounds filled seats. SQLite does not exercise PostgreSQL row locking. No concurrent-load benchmark was run.
- **Work and payments.** Acceptance snapshots minimum pay per period. Both parties sign before funding. Sandbox checkout uses a simulator by default. Optional Razorpay test keys enable test orders and signature verification. The fee is 6% below ₹1,000, 5% below ₹5,000, 4% below ₹20,000 and 3% thereafter. Decimal amounts round half-up to paise. Funding and settlement post balanced debits and credits with unique event keys. Worker completion and employer release unlock mutual reviews. Participants can message each other in job-scoped threads.
- **Operations.** Administrators review verification submissions, moderate users and jobs, inspect KPIs and resolve disputes by release, partial split or refund. Dispute resolution records an audit entry. The demo starts with two pending renewals and one disputed ₹1,001 agreement.
- **Controls.** Argon2 password hashes, signed HttpOnly SameSite=Lax session cookies with Secure in production, token-version revocation on logout, explicit origin checks for writes, one CORS origin, route-level rate limits, role and ownership checks. Proof files default to database storage with a 5 MB size limit and type/signature checks. Mee Seva assistance is a roadmap item.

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

Sprint 9 passed 155 backend tests and 11 Chromium journeys with zero failures. PostgreSQL 17 migration, schema drift and repeat showcase and demo seeding checks passed. The production build succeeded and npm audit reported zero vulnerabilities.

See [Sprint 9 results](docs/SPRINT_9_VERIFICATION.md) and the [deployment guide](docs/DEPLOYMENT_GUIDE.md).
