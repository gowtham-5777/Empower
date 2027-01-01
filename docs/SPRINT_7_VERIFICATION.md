# Sprint 7 verification

31 December 2026 · Windows · Synthetic data only

| Check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short -p no:cacheprovider` | 136 passed, 0 failed in 61.90 s. Includes the 124 existing cases and 12 new cases. One Starlette TestClient deprecation warning. |
| Isolated PostgreSQL 17 | `alembic upgrade head` reached `7a1000000001`. `alembic check` found no drift. The loopback cluster was stopped. |
| `python -m app.db.seed --demo` twice | Both runs returned 22 jobs, 4 engagements, 4 reviews, 14 ledger entries, a Silver worker with 2 completions and one multi-day hold with a four-digit PIN. |
| Frontend `npm run build` | Passed in 34.29 s. Vite warned about a chunk over 500 kB. |
| `npm audit` | 0 vulnerabilities. |
| `npx playwright test` | 7 passed, 0 failed in 1.4 min (direct rerun, exit code 0). Chromium exercised employer PIN display, worker arrival, attendance verification, mutual dimension ratings, Silver tier display and urgent safety pinning. |

## Coverage

The API suite exercises the passport format, edit locks, overlap warnings, standby promotion, chat warnings, participant access, PIN privacy, attendance, balanced settlements, emergency escalation, lifecycle deadlines and trust progression. Existing schema and admin route assertions now expect 20 tables and 12 protected routes. API and Chromium fixtures use disposable SQLite databases. No hosted database, live payments or deployment were changed.

## Operating notes

- Apply the migration online before starting the API. Online upgrades generate PINs for existing funded holds. Legacy agreements retain nullable deadlines. New offers use 09:00 India time on the job start date, or 48 hours after creation if absent. Numeric weeks count as seven days and months as 30. Unrecognized durations default to one day.
- The organization employer and verified worker share the funded **Festival shuttle team** demo. The UI uses PIN verification. The legacy bodyless start-work endpoint still starts work without verifying arrival or creating verified attendance.
- Completion rate uses completed gigs divided by completions plus no-shows. On-time rate compares verified arrivals to scheduled starts and counts no-shows as late. Employer cancellations do not penalize the worker. Late compensation uses the held amount divided by planned days as the daily equivalent.
- The audited admin sweep applies expiry, timeouts and eligible auto-releases when invoked. No background scheduler is installed. Safety reports freeze the agreement pending admin review.
