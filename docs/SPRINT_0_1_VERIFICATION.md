# Sprint 0–1 verification report

Verified on 2026-12-21. Scope is limited to repo bootstrap, schema, seed,
authentication, onboarding, and workspace shells.

## Delivered files

- Hygiene/configuration: `.gitignore`, `.env.example`, `backend/requirements.txt`.
- Backend core: `backend/app/core/{config,security,dependencies,rate_limit}.py`,
  `backend/app/db/{base,session,seed}.py`, and `backend/app/main.py`.
- Models: all 18 entities under `backend/app/models/`, with shared enums/types,
  JSONB on PostgreSQL, foreign keys, indexes, checks, and uniqueness constraints.
- Alembic: `backend/alembic.ini`, `backend/alembic/env.py`,
  `backend/alembic/script.py.mako`, and
  `backend/alembic/versions/4899b0a48e13_initial_schema.py`.
- API/schema: `backend/app/api/{auth,reference,profiles}.py` and
  `backend/app/schemas/{auth,profile}.py`.
- Frontend: `frontend/package.json`, lockfile, Vite/Tailwind/PostCSS configuration,
  `index.html`, and `src/{main,App,Onboarding}.jsx`, `src/api.js`, `src/index.css`.
- Tests: `backend/pytest.ini`, `backend/tests/conftest.py`,
  `test_auth.py`, `test_profiles.py`, `test_reference_and_rbac.py`, `test_schema.py`.
- Documentation: setup guide, this report, and a current-scope notice in README.

Existing empty later-sprint route/schema stubs remain unused. No later-sprint
feature endpoints, payment workflows, admin console, or public showcase were built.

## Repository/toolchain checks

- `git ls-files venv frontend/node_modules`: **0 tracked files**.
- The requested index cleanup completed; existing staged removals were preserved.
- Old `venv/`: absent. A clean Windows Python 3.12 `.venv/` was created.
- `git check-ignore`: passed for venv, .venv, frontend dependencies/build output,
  Python caches, pytest cache, .env, and *.pyc.
- `git diff --check`: clean.
- Backend dependencies installed; frontend lockfile updated.

## Database and seed verification

- Initial migration upgraded successfully against local SQLite.
- Seed CLI ran twice successfully, without duplicate data.
- Tests assert exactly **5 cities, 40 localities, 20 curated categories plus
  Other / Custom Task, 4 demo accounts, 1 worker profile, 2 employer profiles**.
- `alembic check`: **No new upgrade operations detected.**
- Migration upgrade/downgrade/upgrade and metadata parity passed.
- PostgreSQL offline migration and model compilation passed, including JSONB and
  the partial unique active-application index.
- **No live Neon migration or seed was run:** the existing root .env has empty
  DATABASE_URL and DIRECT_DATABASE_URL fields. Those credentials were preserved.

## Pytest

From `backend/`:

```text
../.venv/Scripts/python.exe -m pytest -q --basetemp=.pytest_cache/sprint01-run --tb=short
48 passed, 1 warning in 136.73s (0:02:16)
```

**48 passed; 0 failed; 0 errors.** Coverage includes registration, duplicate
identity handling, cookie attributes, login/logout, stale and expired sessions,
inactive users, privilege rejection, CSRF, login throttling, reference taxonomy,
worker onboarding, both employer tracks, proof validation/privacy, profile updates,
dual-workspace status, seed idempotency, RBAC, and migrations.

The warning is an upstream Starlette TestClient deprecation of its httpx adapter.
The requested httpx-based tests remain functional. The first sandbox run could not
access the system pytest temp directory; the successful run used a repository-local
temporary directory.

## Frontend production build

From `frontend/`, `npm.cmd run build`:

```text
> empower@0.1.0 build
> vite build

vite v6.4.6 building for production...
transforming...
✓ 1687 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.41 kB │ gzip:  0.29 kB
dist/assets/index-Dslvonm0.css   14.64 kB │ gzip:  4.07 kB
dist/assets/index-B_jLDaF_.js   288.44 kB │ gzip: 95.09 kB
✓ built in 14.37s
```

**Exit code 0; zero build errors.** The build needed elevated sandbox access
because esbuild inspects parent directories. No browser E2E suite was added;
that remains Sprint 5 scope.

## Remaining setup and limitations

1. Fill the existing root .env with Neon pooled/direct URLs and a random
   JWT_SECRET_KEY, then follow the setup guide to migrate and seed the intended
   development database. Live Neon verification remains blocked until configured.
2. npm audit reports **2 advisory entries: 1 moderate, 1 high**, associated with
   React Router v6. The offered fixed version is v7; v6 was retained to honor the
   requested stack. No major-version override or forced audit fix was applied.
3. Proof storage is a private local development fallback. Persistent storage and
   shared rate-limit storage need configuration before a multi-instance deployment.
