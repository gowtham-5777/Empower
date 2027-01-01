# Sprint 6 verification

31 December 2026 · Windows · Local synthetic data

| Check | Result |
| --- | --- |
| Backend `python -m pytest -q --tb=short -p no:cacheprovider` | 124 passed, 0 failed in 46.40 s. One Starlette TestClient deprecation warning for httpx. |
| Isolated PostgreSQL 17 | `alembic upgrade head` reached revision `6131fbe90abc`. `alembic check` found no drift. |
| `python -m app.db.seed --demo` twice | Both runs returned 4 users, 19 jobs, 5 documents and 2 manual reviews. The temporary cluster was stopped after the checks. |
| Frontend `npm run build` | Passed in 22.19 s. Vite warned about the lazy 3D hero chunk exceeding 500 kB. |
| `npm audit` | 0 vulnerabilities. |
| `npx playwright test` | 6 passed, 0 failed in 1.2 min. |

## Coverage

- Exercised PNG and JPEG optimization, invalid uploads, PDF review, private file permissions, local storage, checksums, duplicate identities, age and expiry, all three verdicts, worker readiness, driving credentials and business verification.
- Chromium exercised real multipart uploads, local image preview, pending and approved scorecards, admin analysis, private proof and selfie previews, the driving eligibility banner and the empty vacancy bar. Earlier marketplace, payment simulator, dispute and sign-out flows remain covered.
- PostgreSQL checks used an isolated loopback instance. API tests and browser fixtures used disposable SQLite databases. No hosted database or deployment was changed.

## Operating notes

- Run the migration before starting the updated API. New uploads default to database blobs. Legacy local files still require the original upload directory. Set `STORAGE_BACKEND=local` for local files or `cloudinary` with the three credentials in `.env.example`. Live Cloudinary delivery was not tested.
- Use synthetic data. `KYC_PROVIDER=sandbox` checks format, checksums, supplied dates, name similarity and image quality. Registry and selfie alignment are simulated. Cashfree and Setu are reserved provider choices and return HTTP 503 until implemented.
- Aadhaar submissions use an HMAC fingerprint and opaque token. Both files are discarded after analysis to avoid storing visible digits. Admin previews are unavailable for those submissions. Keep the JWT secret stable for duplicate checks across submissions.
- The passport validator follows the supplied pattern of one letter and eight digits. PDFs receive manual visual review. License eligibility checks today and the scheduled start date. Free-text job duration is not parsed.
