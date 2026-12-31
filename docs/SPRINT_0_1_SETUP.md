# Sprint 0–1 setup

## Scope

Repo cleanup, React 18/Vite/Tailwind bootstrap, all 18 schema entities, Alembic,
reference/demo seeding, unified cookie authentication, tiered onboarding, and
worker/employer workspace shells. Marketplace, matching, contracts, payments,
chat, reviews, admin operations, and the public showcase have no feature routes yet.
Their schema tables exist as required by the master plan.

## Windows development

Use Python 3.12+ and a Node version supported by Vite 6. From the repository root:

```powershell
py -3.12 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
# Copy only if .env does not already exist.
Copy-Item .env.example .env
./.venv/Scripts/python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated value in the single `JWT_SECRET_KEY` field in the root `.env`.
Preserve existing configuration. The API refuses an empty, short, or example secret.
Set `DATABASE_URL` to the Neon pooled URL, and `DIRECT_DATABASE_URL` to the same
database's direct URL, both with `sslmode=require`. Alembic prefers the direct URL
and falls back to the runtime URL if it is absent. Runtime pooling uses
`pool_pre_ping=True` and `pool_recycle=300`.

For local-only development without Neon, use `DATABASE_URL=sqlite:///./empower.db`
and leave `DIRECT_DATABASE_URL` empty. SQLite is also used in the automated tests;
it is not a substitute for checking the migration on a Neon development branch.
Production configuration requires PostgreSQL and an HTTPS frontend URL.

```powershell
Set-Location backend
../.venv/Scripts/python.exe -m alembic upgrade head
../.venv/Scripts/python.exe -m app.db.seed --demo
../.venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open **http://localhost:5173**. Use the hostname matching `FRONTEND_URL`;
the Vite `/api` proxy forwards to `http://127.0.0.1:8000`.

## Seed and demo accounts

The seed creates five cities, eight localities each, 20 curated categories plus
Other / Custom Task. Re-running does not duplicate rows, reset passwords, promote
existing accounts, or overwrite profiles. Without `--demo`, only reference data is
seeded. Demo seeding is rejected in production.

| Account | Email |
| --- | --- |
| Admin | admin@empower.demo |
| Verified worker | worker@empower.demo |
| Individual employer | individual@empower.demo |
| Organization employer | organization@empower.demo |

Default demo password: `EmpowerDemo!2026`. Override `DEMO_PASSWORD` before initial
seeding if desired; the login helper fills the default password. All demo
verification records are explicitly synthetic. The admin can sign in, but the
admin console is reserved for Sprint 4 and is not exposed.

## API contract

- `POST /api/auth/register`: JSON `email`, `phone`, `password` (10–128 characters).
- `POST /api/auth/login`: JSON `email`, `password`.
- `POST /api/auth/logout`: expires the cookie and atomically increments
  `token_version`, invalidating all previously issued sessions for that account.
- `GET /api/auth/me`: safe identity fields plus nullable `worker_profile` and
  `employer_profile` summaries, including `onboarding_completed` and verification status.
- `GET /api/reference/cities`, `/localities?city_id=1`, `/categories`.
- `POST /api/profiles/worker` and `POST /api/profiles/employer`: multipart fields
  `data` (JSON string) and `proof_file` (PDF, PNG, JPEG; up to 5 MB).
- `PUT` on the same profile URLs updates an existing profile; proof metadata/file
  must be supplied together. Changing employer type requires a fresh proof.
- `GET /api/profiles/worker` and `GET /api/profiles/employer`: own profile, gated
  by completed onboarding.
- `GET /api/profiles/documents/{id}`: authenticated owner/admin download; files
  are never mounted as publicly accessible static files.

All mutating requests require an exact trusted `Origin` header, or a same-origin
`Referer`. Browser requests supply this automatically. CLI/API clients must send
`Origin: http://localhost:5173`. Auth uses an HttpOnly, SameSite=Lax cookie;
Secure is enabled in production. Never put JWTs in browser storage.

Worker `data` example:

```json
{
  "full_name": "Example Worker",
  "city_id": 1,
  "locality_id": 1,
  "primary_category_ids": [1],
  "skills": ["Driving"],
  "experience_years": 3,
  "expected_wage": "900.00",
  "wage_unit": "DAILY",
  "availability_status": "AVAILABLE",
  "languages": ["Telugu", "Hindi"],
  "proof": {"doc_type": "DRIVING_LICENSE", "doc_number_masked": "****1234"}
}
```

Resolve real IDs using the reference endpoints. Individual employers supply
`employer_type: INDIVIDUAL`, `display_name`, city/locality, and personal ID proof.
Organization employers supply `employer_type: ORGANIZATION`, `display_name`
(authorized contact), `business_name`, `industry`, `business_reg_number`,
city/locality, and GSTIN, shop-establishment, or trade-license proof. Contact phone
comes from the unified account. Aadhaar is not an accepted document type;
document numbers must be masked as four asterisks followed by the last four
alphanumeric characters.

Completed onboarding unlocks a workspace while verification remains pending.
Each workspace has a distinct theme and the switcher routes to the other
workspace's onboarding gate when needed.

## Verification

```powershell
Set-Location backend
../.venv/Scripts/python.exe -m pytest -q
../.venv/Scripts/python.exe -m alembic check
Set-Location ../frontend
npm.cmd run build
```

Tests migrate isolated temporary SQLite databases, exercise the HTTP API with
real password hashing and signed cookies, test RBAC dependencies, perform
migration upgrade/downgrade/upgrade, and compile PostgreSQL JSONB DDL. Test-only
guard routes are registered solely by the test harness.

## Current operational limitations

- Live Neon migration and seed verification require configured credentials.
- Proofs use the local development upload directory. A production deployment
  needs persistent private storage; no public upload serving is provided.
- SlowAPI uses in-process storage in this bootstrap. A multi-process deployment
  will need a shared rate-limit store.
- React Router v6 is retained as requested. The installation audit reports two
  advisory entries (one moderate, one high), with fixes offered in v7. The app
  uses fixed internal navigation targets and does not use SSR hydration.
- The root README's historical product and setup narrative includes later
  sprints. This guide describes the executable Sprint 0–1 implementation.