# Sprint 5 verification

29 December 2026 · Windows · Python 3.12.10 · Node 26.15.0

| Check | Final result |
| --- | --- |
| Backend · `python -m pytest -q --tb=short -p no:cacheprovider` | 92 passed, 0 failed in 28.73 s. One Starlette TestClient deprecation warning about httpx. |
| PostgreSQL 17.12 · `python -m alembic upgrade head` | Passed on a fresh loopback cluster. `alembic current` reported `237ba762e210 (head)`. |
| PostgreSQL · `python -m alembic check` | Passed. No new upgrade operations detected. Server stopped after verification. |
| Frontend · `npm run build` | Vite 6.4.6 built 2,324 modules in 23.73 s. One chunk-size warning for the lazy hero. |
| `npm audit` | 0 vulnerabilities across all severities. |
| `npx playwright test` | Chromium, 1 worker, 4 passed, 0 failed in 39.8 s. Zero console errors and zero uncaught page errors on monitored pages. |

## Build evidence

| Output | Minified kB | Gzip kB |
| --- | ---: | ---: |
| `index-urPHr6pp.js` | 365.21 | 118.53 |
| `HeroScene3D-DdQF7GPc.js` | 850.64 | 229.64 |
| `index-oxIQm1x2.css` | 27.49 | 7.41 |

The built HTML references the main JS and CSS. The main bundle contains `import("./HeroScene3D-DdQF7GPc.js")`. Workspace login tests check resource timing for absence of the hero request. The scene uses Three 0.170.0, Fiber 8.18.0 and Drei 9.122.0 with React and React DOM 18.3.1. Strict peer installation succeeded. npm warned that the transitive three-mesh-bvh 0.7.8 is deprecated. The scene does not use BVH functionality.

## Browser coverage

The runner migrates and demo-seeds temporary SQLite storage, overrides both database URLs, disables dotenv loading in the fixture, and serves the production build via Vite preview. No live Neon instance was used. Node emitted a terminal color-setting warning outside the browser.

1. **Discovery · 4.3 s.** Matched the five city counts to the overview response, selected Hyderabad, checked the preview and 390 px layout, forced reduced-motion SVG, filtered two driving listings and followed the sign-in prompt.
2. **Organization · 2.9 s.** Checked workspace colors, published a 12-seat bulk campaign, switched to worker onboarding, uploaded synthetic proof, entered the worker dashboard and confirmed the owner could not apply.
3. **Contract · 7.2 s.** Two browser contexts published, applied, accepted, signed, saw the legal notice and simulated checkout. The rendered funding ledger showed 100,100 paise on each side. Checked chat delivery, start, completion, release and two reviews.
4. **Admin · 1.9 s.** Checked dashboard KPIs, approved a renewal, confirmed partial settlement and found both actions in the audit log.

Suite duration includes setup and teardown. A separate local Chrome run showed the WebGL globe and city labels. The final suite ran in Playwright Chromium. Browser tests exercise the simulator. Hosted Vercel and Render routing, Safari cookies, external Razorpay checkout, Docker image execution and concurrent PostgreSQL traffic remain unverified. See the [deployment checklist](DEPLOYMENT_GUIDE.md).
