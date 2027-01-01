# Sprint 9 verification

1 January 2027 · Windows · Local synthetic data

| Check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short -p no:cacheprovider` | 155 passed, 0 failed in 31.14 s. All 147 previous cases plus 8 new cases. Starlette TestClient deprecation warning. |
| Isolated PostgreSQL 17 | `python -m alembic upgrade head` reached revision `9a1000000001`. `python -m alembic check` found no drift. |
| Production configuration, twice | `python -m app.db.seed --showcase` kept one inactive publisher, 5 cities, 40 localities, 21 categories and 15 future open samples, three per city. No applications or engagements. |
| Development configuration, twice | `python -m app.db.seed --demo` on the same temporary cluster kept 37 jobs (15 samples plus 22 demo), 6 applications, 4 engagements, 4 escrow records, 14 ledger entries, 4 reviews and 54 events. All table counts matched within each pair of runs. Server stopped. |
| Frontend `npm run build` | Passed in 9.00 s. Vite warned about the lazy 3D hero chunk (916.22 kB minified). |
| `npm audit` | 0 vulnerabilities reported. |
| `npx playwright test` | 11 passed, 0 failed in 45.8 s. All 8 previous journeys plus 3 new journeys. Terminal color warnings. |

New tests cover sample distribution, locked login with a known password hash, application rejection, password validation, cookie revocation and event privacy. Chromium checked branding, policies, pricing, 404 recovery, sample badges, worker guidance, print media and PDF generation, and continued access after a password change.

## Pre-push audit

The index was empty of staged changes. The tracked file list and unignored working files contained no real `.env`, SQLite databases, virtual environments, dependency folders or build outputs. `git diff --check` passed. A pattern scan of the index and working files found no live credentials. Existing local demo defaults, synthetic test credentials and placeholders in examples remain. This review did not scan historical commits. The working tree includes uncommitted work from prior sprints.

No push, hosted deployment or production data changes were made. Configure the canonical social preview origin and review the privacy contact, retention schedule and terms before accepting real user data. The pilot uses synthetic records and sandbox payments.
