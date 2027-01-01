# Unified Vercel (Free Hobby) + Neon PostgreSQL in Singapore

Use this for a personal, non-commercial portfolio pilot with synthetic data and sandbox payments. Stay within [Hobby limits](https://vercel.com/docs/plans/hobby) and [Neon Free quotas](https://neon.com/pricing). Check storage regularly because synthetic proofs occupy database space. Review privacy contacts, retention and terms before collecting real data.

## 1. Choose the region and origin

1. Create a Neon Free project on AWS Asia Pacific (Singapore), `ap-southeast-1`. In [Connect](https://neon.com/docs/connect/connect-from-any-app) select an empty database, branch and role. Copy the pooled URL and then disable pooling to copy the direct URL for the same target. Preserve TLS parameters.
2. In Vercel Hobby import the repository as **one project**. Choose root `./` and framework **Other**. Leave build overrides off. Reserve a stable project name and identify its production HTTPS origin. If the assigned hostname differs, correct the variables below and redeploy.
3. Root `vercel.json` runs `npm ci --prefix frontend` and `npm run build --prefix frontend`, publishes `frontend/dist` and pins the [function region](https://vercel.com/docs/regions) to `sin1`. The [Python runtime](https://vercel.com/docs/functions/runtimes/python) installs root requirements and serves `api/index.py`. Same-origin API rewrites precede the SPA fallback. Keep Vercel system variables exposed so the engine detects `VERCEL`.

## 2. Set Production environment variables before deploying

Use Vercel project Settings → Environment Variables. Keep secrets out of Git, browser variables and previews. Use a separate database and origin for any previews.

| Name | Production value |
| --- | --- |
| DATABASE_URL | `postgresql://ROLE:PASSWORD@ENDPOINT-pooler.ap-southeast-1.aws.neon.tech/DB?sslmode=require` from Neon |
| DIRECT_DATABASE_URL | Matching direct URL without `-pooler`. Required in the migration shell, optional in Vercel runtime |
| JWT_SECRET_KEY | Private random hex string generated below |
| ENVIRONMENT | `production` |
| FRONTEND_URL | Exact HTTPS origin, e.g. `https://your-empower.vercel.app` without trailing slash |
| RAZORPAY_KEY_ID | Test ID beginning `rzp_test_` or omit both keys for simulation |
| RAZORPAY_KEY_SECRET | Matching test secret or omit with ID |
| CRON_SECRET | Second independent random hex string |
| VITE_ENABLE_DEMO_LOGIN | `false` |
| STORAGE_BACKEND | `db` (default). Function-local files are temporary |
| VITE_SITE_URL | Canonical HTTPS origin for public metadata |

Generate each secret separately in a private terminal with `python -c "import secrets; print(secrets.token_hex(32))"`. Only the VITE variables above are public.

## 3. Migrate and seed once

From the repository root in a trusted Python 3.12 virtual environment, inject the production database URLs, ENVIRONMENT, FRONTEND_URL and JWT_SECRET_KEY into the shell. Confirm the database and branch first. Run these commands serially outside Vercel builds.

```sh
python -m pip install -r requirements.txt
cd backend
python -m alembic upgrade head
python -m alembic check
python -m app.db.seed --showcase
```

Alembic uses the direct connection. Showcase seeds five cities, 40 localities, 21 categories, one inactive publisher and 15 sample jobs. Rerunning refreshes future dates. Avoid demo seeding in production. Run future migrations once before releasing compatible code.

## 4. Deploy and provision access

Click Deploy. Verify the function runs in Singapore and `/api/health` returns JSON with `status=ok`, `database=connected` and `environment=production`. Once live, set `VITE_SITE_URL` and `FRONTEND_URL` to the final origin and redeploy. Inspect the homepage source for an absolute `og:image` ending in `/og-card.png` and the correct `og:url`. Vite otherwise uses `VERCEL_PROJECT_PRODUCTION_URL` when available.

### Private administrator

Register a fresh private email through production sign-up with a unique password generated and stored in a password manager. Verify the account ID, email and phone directly in the database before granting access. From a restricted database console run the following with the verified values. Confirm exactly one matching row before committing.

    BEGIN;
    UPDATE users SET is_admin = TRUE, token_version = token_version + 1
    WHERE id = <verified_id> AND email = '<verified_email>' AND is_active RETURNING id, email;
    COMMIT;

Roll back on any mismatch. Sign in again and verify a separate ordinary account cannot open the console. Keep credentials out of Vite variables, source control and demo settings.

## 5. Smoke-test from the Vercel domain

- Open `/api/health` and `/api/public/overview`. Expect JSON and five cities after seeding. Refresh `/jobs` directly and check the filters.
- In Chrome and Safari, use a fresh session to sign in. Inspect network requests for the Vercel host and the session cookie for HttpOnly, Secure, SameSite=Lax, Path=/ and no Domain. Reload a protected route and confirm `/api/auth/session` returns the same account. Log out and confirm it returns null.
- Check the public network, reduced-motion fallback, and a workspace opened directly. Only the motion-enabled landing page should request the hero bundle. Use synthetic proofs and the simulator for checkout.
- For 403s compare the browser Origin with `FRONTEND_URL`. For HTML on API routes check rewrite order. For 503s check Vercel function logs, database branch, TLS and URL settings without printing secrets.

## 6. Verify the daily sweep

Check Cron Jobs in Vercel after the production deployment. [Hobby scheduling](https://vercel.com/docs/cron-jobs/usage-and-pricing) runs `0 3 * * *` once during the 03:00 UTC hour (11:00–11:59 Singapore). Expiry, offer timeouts and automatic releases can wait until the next run. Vercel sends a [bearer token](https://vercel.com/docs/cron-jobs/manage-cron-jobs) on GET `/api/internal/lifecycle-sweeps`. An external scheduler may instead POST with `X-Cron-Secret` set to the same secret. Avoid duplicate schedules.

An unauthenticated request should return 401, or 503 if no key is configured. Check the scheduled response counts and SYSTEM activity after the first run. An authorized manual invocation changes eligible records.
