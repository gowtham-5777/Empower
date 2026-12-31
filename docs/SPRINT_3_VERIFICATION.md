# Sprint 3 verification

28 December 2026

| Check | Result |
| --- | --- |
| Backend · `python -m pytest -q --tb=short -p no:cacheprovider` | 72 passed in 16.83 s, including 8 new cases. One upstream Starlette TestClient deprecation warning. |
| Isolated local PostgreSQL 17 · `alembic upgrade head` and `alembic check` | Passed. No schema drift. The existing 18 models required no migration. The temporary server was stopped. |
| Frontend · `npm.cmd run build` | Vite built 1,726 modules in 8.03 s. Gzipped JS 111.15 kB and CSS 5.36 kB. |

The SQLite API tests exercise participant and role checks, dual signing, invalid transitions, sandbox order reuse, live-key rejection, mocked Razorpay orders, valid and invalid HMAC signatures, duplicate callbacks, balanced funding and release, and dispute freezes at all three eligible stages. They also cover chat isolation and pagination, notification ownership, mutual reviews, duplicate rejection and rating recalculation across jobs.

Both signatures activate the agreement. Either participant can start work after funding. Only funding and release move ledger balances. The simulator expects `pay_sandbox_{engagement_id}` for the stored sandbox order. No real payments or bank payouts are enabled.

Browser interactions and hosted Razorpay Test Checkout were not exercised. No live Neon changes were made.
