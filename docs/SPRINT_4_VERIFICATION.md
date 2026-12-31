# Sprint 4 verification

29 December 2026

| Check | Result |
| --- | --- |
| Backend · python -m pytest -q --tb=short -p no:cacheprovider | 83 passed in 11.64 s, including 11 new cases. One upstream Starlette TestClient deprecation warning. |
| Isolated PostgreSQL 17 · alembic upgrade head and alembic check | Passed with no schema drift. No migration needed. |
| PostgreSQL · python -m app.db.seed --demo twice | 4 users, 18 open jobs, 1 filled job, 3 applications, 2 pending renewal documents, 1 open dispute and ₹1,001 held. The temporary server was stopped. |
| Frontend · npm.cmd run build | Passed in 5.37 s with 1,730 modules. Gzipped JS 115.03 kB and CSS 6.04 kB. |

SQLite API tests cover all 11 admin routes for 401 and 403, KPIs, verification decisions, participant responses, all settlement modes, duplicate decisions, session revocation, moderation, audit filtering, ORM audit immutability and rollback after a failed audit insert. Earlier tests use the pre-operations fixture. Sprint 4 tests exercise the enriched seed.

Partial settlements round the gross share and prorated fee half-up in paise. A 33% award on ₹1,001 pays ₹313.81 to the worker, refunds ₹670.67 and posts ₹16.52 in fees. Released volume counts net worker credits. Fees are reported separately. Partial settlements use RELEASED and COMPLETED.

Demo renewals leave the existing verified badges in place until review. Proof references and dispute evidence are synthetic. The audit log is append-only through the API and ORM. Direct database writes are outside those guards.

Browser interactions and concurrent PostgreSQL requests were not exercised. No live Neon changes or Sprint 5 work were performed.
