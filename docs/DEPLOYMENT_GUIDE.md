# Deploying an EMPOWER portfolio sandbox

Set VITE_ENABLE_DEMO_LOGIN=false in Vercel before building and redeploy after changes. Only local development and the isolated Playwright build should enable it. Never promote test artifacts or reuse a demo database.

## 1. Prepare the database and frontend origin

1. Create an empty Neon Postgres project or an empty database for this deployment. Choose a region close to the API. In the [Neon connection dialog](https://neon.com/docs/connect/connect-from-any-app) select the same branch, database and role for both URLs.
2. Copy the pooled PostgreSQL URL (host containing `-pooler`) for `DATABASE_URL`. Turn off pooling and copy the direct URL for `DIRECT_DATABASE_URL`. Preserve TLS parameters such as `sslmode=require`. Use the `postgresql://` scheme. Store both as backend secrets only.
3. Import the repository in Vercel with root `frontend`, framework Vite, install `npm ci`, build `npm run build` and output `dist`. Reserve a stable production hostname. API calls will work after step 4. Use the production origin, for example `https://your-empower.vercel.app`, without a path or trailing slash.

## 2. Configure Render

Create a [Docker web service](https://render.com/docs/docker) with root `backend`, Dockerfile `./Dockerfile` and build context `.`. Leave the start command blank. Set health check path `/api/health`. Start with one instance.

| Variable | Value |
| --- | --- |
| ENVIRONMENT | `production` |
| FRONTEND_URL | Exact HTTPS origin from step 1 |
| DATABASE_URL / DIRECT_DATABASE_URL | Pooled / direct URLs from step 1 |
| JWT_SECRET_KEY | Generate privately with `python -c "import secrets; print(secrets.token_hex(32))"` |
| JWT_ALGORITHM / ACCESS_TOKEN_EXPIRE_MINUTES | `HS256` / `120` |
| PORT | Use Render's injected value |
| UPLOAD_DIR | `/var/data/uploads` on a mounted persistent disk if proofs must survive redeploys |
| RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET | Leave both unset for simulation. Only test credentials are supported. |
| ALLOW_PORTFOLIO_DEMO_SEED | false (legacy override ignored in production) |
| DEMO_PASSWORD | Local fixtures only. Omit in production. |

The container runs `alembic upgrade head` and starts Uvicorn only on success. Serialize deployments to avoid concurrent migrations. Before scaling, move migrations into a single deployment job and remove the startup migration. Uvicorn listens on `0.0.0.0:$PORT` with [proxy headers](https://www.uvicorn.org/settings/) and trusts forwarded headers from all peers. Use this command only behind trusted ingress that sanitizes forwarded headers. Restrict trusted peers if exposing the server elsewhere. Verify the forwarded scheme and client IP before relying on IP limits.

After deploy, check `https://YOUR-SERVICE.onrender.com/api/health` for `status=ok`, `database=connected` and `environment=production`. A database failure yields 503. The default container filesystem is disposable. Keep proof storage private and configure a persistent disk before relying on stored uploads.

## 3. Seed once

Use a Render shell or a secured one-off process with the same environment, running from the backend directory. Verify the target database first.

```sh
python -m alembic current
python -m alembic check
python -m app.db.seed
```

The command above seeds reference data only. For a curated production pilot, run the following from `backend/` after applying migrations.

```sh
python -m app.db.seed --showcase
```

This includes the reference data. Expect three **Pilot sample** listings per launch city and one inactive internal publisher. Repeat to refresh future dates. Verify that the overview reports 15 samples and that applying is blocked. Leave `VITE_ENABLE_DEMO_LOGIN=false`. Sprint 9 verification passed 155 backend tests and 11 Chromium journeys. See [verification](SPRINT_9_VERIFICATION.md).

For absolute social preview URLs, set `VITE_SITE_URL` to the canonical HTTPS origin at build time or use Vercel’s `VERCEL_PROJECT_PRODUCTION_URL`. Before inviting real users, publish the operator’s privacy contact and retention schedule and obtain legal review of the pilot terms. Use synthetic data throughout the pilot.

Production rejects demo seeding, quick login, and password or cookie access for the reserved @empower.demo domain. Retire old demo deployments and rotate their signing keys.

### Private administrator

Register a fresh private email through production sign-up with a unique password generated and stored in a password manager. Verify the account ID, email and phone directly in the database before granting access. From a restricted database console run the following with the verified values. Confirm exactly one matching row before committing.

    BEGIN;
    UPDATE users SET is_admin = TRUE, token_version = token_version + 1
    WHERE id = <verified_id> AND email = '<verified_email>' AND is_active RETURNING id, email;
    COMMIT;

Roll back on any mismatch. Sign in again and verify a separate ordinary account cannot open the console. Keep credentials out of Vite variables, source control and demo settings.

## 4. Connect Vercel

In `frontend/vercel.json` replace exactly `https://replace-empower-api.onrender.com` with the assigned Render origin. Keep `/api/:path*` on both sides of the first [rewrite](https://vercel.com/docs/rewrites). Keep the SPA fallback last. Deploy the updated frontend to the reserved production domain. No frontend database URL, JWT secret or payment secret is required. Update Render's `FRONTEND_URL` if the canonical domain changes. Preview domains cannot submit writes using the production allowlist.

## 5. Smoke-test from the Vercel domain

- Open `/api/health` and `/api/public/overview`. Expect JSON and five cities after seeding. Refresh `/jobs` directly and check the filters.
- In Chrome and Safari, use a fresh session to sign in. Inspect network requests for the Vercel host and the session cookie for HttpOnly, Secure, SameSite=Lax, Path=/ and no Domain. Reload a protected route and confirm `/api/auth/session` returns the same account. Log out and confirm it returns null.
- Check the public network, reduced-motion fallback, and a workspace opened directly. Only the motion-enabled landing page should request the hero bundle. Use synthetic proofs and the simulator for checkout.
- For 403s compare the browser Origin with `FRONTEND_URL`. For HTML on API routes check rewrite order. For 503s check Render logs, database branch, TLS and URL settings without printing secrets.

## Scheduled lifecycle sweeps

Set the same private random CRON_SECRET_KEY on the API and external scheduler. Keep it out of public frontend variables, logs and source control. Set API_BASE_URL to the HTTPS backend origin. For example, run this entry every 15 minutes on a cron host with both variables injected into its environment.

~~~cron
*/15 * * * * curl --fail --silent --show-error --max-time 120 -X POST -H "X-Cron-Secret: $CRON_SECRET_KEY" "$API_BASE_URL/api/internal/lifecycle-sweeps"
~~~

The endpoint uses header authentication and needs no browser cookie or Origin. A missing server key disables it (503). Invalid credentials return 401. Monitor failures and the returned expired_jobs, timed_out_offers and auto_released_engagements counts. Successful runs appear as SYSTEM activity. Configure the reverse proxy to replace untrusted forwarded headers before using logged IPs for attribution.
