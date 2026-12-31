# Sprint 5.5 verification

30 December 2026 · Local Windows workspace · Chromium · One Playwright worker

| Check | Final result |
| --- | --- |
| Backend · `python -m pytest -q --tb=short -p no:cacheprovider` | 93 passed, 0 failed in 17.33 s. One Starlette TestClient deprecation warning about httpx. |
| Frontend · `npm run build` | Passed in 9.12 s. Vite 6.4.6 transformed 2,327 modules. One warning for the lazy chunk exceeding 500 kB. |
| Frontend · `npm audit` | 0 vulnerabilities. |
| Frontend · `npx playwright test` | 5 passed, 0 failed in 37.5 s including setup. No uncaught page errors or console errors on monitored pages. Node emitted terminal color warnings. |

## Production build

| Asset | Minified kB | Gzip kB |
| --- | ---: | ---: |
| index-CJYGEy4g.js | 374.38 | 121.85 |
| index-DhyeVcO6.css | 32.17 | 8.54 |
| HeroScene3D-C79vsYh5.js | 916.22 | 252.02 |

The HTML loads the main JS and CSS. The main JS dynamically imports HeroScene3D and contains none of the demo panel or demo account labels checked. Direct workspace sign-ins assert that the browser never requests the hero. Studio lighting uses local Lightformers. A separate Chromium production smoke test with intercepted API fixtures and software WebGL found zero demo panels, rendered the canvas and selected Mumbai with no browser errors.

## Browser coverage

1. Checked five live city totals, city selection, 390 px width, reduced-motion fallback, category filters and the public sign-in path.
2. Published a bulk campaign, switched profiles, completed worker onboarding, checked self-application prevention and measured mobile dialog bounds. Closed with Escape and used the navigation drawer.
3. Submitted an application, followed the employer notification to applicants, accepted, signed, simulated payment, checked the rendered ₹1,001.00 ledger and balanced entries, exchanged messages, completed work and published both reviews.
4. Reviewed an applicant, checked a 50% split including the ₹500.50 refund, confirmed resolution, inspected readable audit actions and checked the suspension warning. Measured decision dialogs and signed out as admin.
5. Measured the landing count before publishing, returned through in-app navigation and confirmed an exact increase of one. Checked the ordinary account had no console switch, logout returned HTTP 204, feedback appeared and the login route persisted after refresh.

## Additional findings and fixes

- The public endpoint lives in `backend/app/main.py`. Its live aggregate previously counted only jobs in active cities. The total now includes all OPEN postings, while the map lists launched cities. A regression test deactivates a city and checks the aggregate and no-store header.
- Quick login was reachable through the API with a legacy production seed override. Production now blocks demo seeding, direct demo routes, reserved demo-domain registration, password access and old demo sessions. The private administrator procedure is in [the deployment guide](DEPLOYMENT_GUIDE.md). Local development requires explicit opt-in. Playwright builds into dist-e2e to keep production output separate.
- The first submit button could save a draft on Enter. Publishing now comes first and is the fallback. Mutations invalidate overview and public listing caches as well as workspace data.
- The verification queue lacked an explicit employer subtype. The API now returns the applicant role. Verification and job moderation alerts now include destinations.
- Corrected singular applicant, experience, opening, job and star labels, raw verification badges, ISO application dates and timezone-free SQLite timestamps. Added loading feedback to the ledger and prevented closing busy settlement forms.
- Ledger and dispute API amounts are rupees. Gateway orders use paise. Confirmed the shared paise conversion maps 100100 to ₹1,001.00. Browser checks reject raw 100100 and 100,100 in the monitored settlement views.

## Limits

The suite uses temporary SQLite storage with synthetic data and simulated payments. Hosted routing, production credentials, live PostgreSQL traffic, external Razorpay checkout, Safari and physical mobile GPU performance were outside this local run. No deployment or live database changes were made.
