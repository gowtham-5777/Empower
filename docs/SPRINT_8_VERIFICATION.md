# Sprint 8 verification

31 December 2026 · Windows · Synthetic data

| Check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short -p no:cacheprovider` | 147 passed, 0 failed in 17.73 s. All 136 previous cases plus 11 new cases. One Starlette TestClient deprecation warning. |
| Isolated PostgreSQL 17 | `alembic upgrade head` reached `8a1000000001` with 21 application tables. `alembic check` found no drift. The loopback server was stopped. |
| `python -m app.db.seed --demo` twice | Both runs produced 54 events across four actors, 22 jobs, six applications, four engagements, four escrow records, 14 ledger entries and four reviews. All table counts matched. |
| Frontend `npm run build` | Passed in 11.91 s. Vite warned about a chunk over 500 kB. |
| `npm audit` | 0 vulnerabilities. |
| `npx playwright test` | 8 passed, 0 failed in 48.6 s. Chromium emitted a terminal color setting warning. |

API tests cover append-only enforcement, rollback, nested secret filtering, authentication, KYC, both job publication paths, applications, payment retries, arrival, safety, moderation, admin permissions, activity queries, CSV escaping, dossiers and cron authentication. The browser journey checks actor search, category filtering, details, CSV download, profile scores, KYC, sandbox totals, timeline and governance controls.

Date filters use inclusive UTC days. The inspector returns the 25 latest actor events and loads further pages from the activity API. Demo activity is synthetic. No hosted data or payment settings changed. No external scheduler was installed. See the [deployment guide](DEPLOYMENT_GUIDE.md#scheduled-lifecycle-sweeps) for configuration.
