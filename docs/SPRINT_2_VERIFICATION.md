# Sprint 2 verification

27 December 2026

## Results

| Check | Outcome |
| --- | --- |
| Backend | 64 passed, 0 failed, 0 errors in 4.93 s. One upstream Starlette TestClient httpx deprecation warning. |
| PostgreSQL 17, isolated local instance | Alembic upgraded all 18 tables and the application reasons revision. `alembic check` found no drift. |
| Demo seed, twice on local PostgreSQL | Both runs returned 5 cities, 40 localities, 21 categories, 4 users, 18 jobs and 2 applications. |
| Concurrent local PostgreSQL transactions | Two independent sessions raced for one seat. One acceptance succeeded and the other received HTTP 409. The job became FILLED with one pending engagement and one worker notification. |
| Live Neon | Blocked before connecting. DNS resolution failed for both the configured pooler and the derived direct host. No live migration or seed completed. |
| Production build | Vite 6.4.6 transformed 1,716 modules in 4.71 s. HTML 0.41 kB, CSS 17.78 kB, JS 326.82 kB. Gzip sizes 0.30, 4.98 and 107.03 kB. |
| npm audit | Zero vulnerabilities with react-router-dom 7.18.8. |

From `backend/` run `../.venv/Scripts/python -m pytest -q --tb=short -p no:cacheprovider`. Windows denied access to the repository pytest cache. Tests used system temporary directories and isolated SQLite databases. Only SQLite test settings lower Argon2 costs. Development and production retain pwdlib recommended settings. From `frontend/` run `npm.cmd run build` and `npm.cmd audit`. Browser interactions were not verified.

## Live database prerequisites

The existing root .env was left unchanged. Both database variables currently point to a pooler. Verify the endpoint in Neon and DNS access, set DIRECT_DATABASE_URL to the direct connection, and populate the empty JWT_SECRET_KEY with a random secret. Live attempts used a process-only key and a direct host derived by removing the pooler suffix. From backend with the virtual environment active, run `alembic upgrade head` and `python -m app.db.seed` twice. The default command only seeds references. For development demos use `python -m app.db.seed --demo` twice and compare counts. Demo seeding is blocked in production.

## Implementation decisions

- The 40 category and skill points split into 25 for category and 15 proportional to matched skills. When no skills are required the category gets all 40. Locality earns 30, same city alone 20. A compatible pay frequency and adequate maximum earn 15. Availability, verification and rounded rating each contribute up to 5. Applications freeze both score and reasons.
- Best-match ordering evaluates the filtered set in memory before slicing the page. This may need database-side ranking at higher volumes.
- Acceptance freezes the minimum listed amount for one stated pay period. The fee is 6% below ₹1,000, 5% from ₹1,000, 4% from ₹5,000 and 3% from ₹20,000, rounded half up to paise. The blueprint leaves these breakpoints unspecified.
- Hiring locks the parent job before application rows. There is no signing, payment, chat, review, admin or 3D interface in this sprint.

## Changed files

Paths use braces to group related files.

- `backend/alembic/versions/{4899b0a48e13_initial_schema,237ba762e210_match_reasons}.py`
- `backend/app/{main,core/security,db/seed,models/application}.py`
- `backend/app/api/{jobs,applications}.py`, `backend/app/schemas/{job,application}.py`
- `backend/app/services/{matching_service,job_service,application_service}.py`
- `backend/tests/{conftest,test_marketplace}.py`
- `frontend/{package.json,package-lock.json}`, `frontend/src/{App.jsx,market.css}`
- `frontend/src/context/AuthContext.jsx`, `frontend/src/layouts/{WorkerLayout,EmployerLayout,WorkspaceFrame,WorkspaceSwitcher}.jsx`
- `frontend/src/services/{api,authService,referenceService,jobService,applicationService,useAction}.js` including the moved `src/api.js`
- `frontend/src/components/common/{Fields,Match,UI}.jsx`
- `frontend/src/pages/{auth/AuthPage,onboarding/Onboarding}.jsx` including the moved `src/Onboarding.jsx`
- `frontend/src/pages/worker/{Dashboard,Jobs,Applications}.jsx`
- `frontend/src/pages/employer/{Jobs,JobForm,Applicants}.jsx` with dashboard and management views sharing Jobs
- `docs/SPRINT_2_VERIFICATION.md`
