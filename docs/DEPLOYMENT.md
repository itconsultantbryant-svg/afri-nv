# Novixa deployment — Neon (Postgres) + Render (API) + Vercel (web)

| Piece                          | Host                                    |
| ------------------------------ | --------------------------------------- |
| PostgreSQL + pgvector          | **Neon**                                |
| Django API + Celery + Redis    | **Render** (`render.yaml`)              |
| Next.js frontend               | **Vercel** (`apps/web`)                 |

> Neon is the database. Render is only the API/worker host. The Vercel frontend
> talks to Render through same-origin `/api/v1` Route Handlers.

---

## 0. Neon Postgres

1. Create/restore a Neon project and branch (the repo uses `novixa-main`).
2. Copy the **pooled** connection string (add `?sslmode=require`) and use it as
   `DATABASE_URL` on Render. For migrations that need DDL through the pooler,
   use the **direct** (non-pooled) host instead.
3. Enable pgvector on the branch (Django migrations attempt this too):

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

4. Run migrations and seed the plan catalog:

```bash
python manage.py migrate --noinput
python manage.py shell -c "from apps.billing.infrastructure.dependencies import get_billing_service; get_billing_service().seed_plans()"
```

Never commit `DATABASE_URL`. Put it in Render's `novixa-secrets` env group.

---

## 1. Backend on Render

`render.yaml` defines:

- `novixa-api` — Django (Docker)
- `novixa-celery` — Celery worker
- `novixa-redis` — Redis

The blueprint expects `DATABASE_URL` to be supplied manually (Neon). It also
sets `TRIAL_DAYS=14`, `TRIAL_REQUIRES_CARD=False`, and anonymous public
analytics defaults.

### Deploy

1. Push the repo to GitHub.
2. Render → **New** → **Blueprint** → select the repo (uses `render.yaml`).
3. Fill sync:false env vars in the dashboard:

```
DATABASE_URL=postgresql://USER:PASSWORD@ep-xxxx-pooler.region.aws.neon.tech/neondb?sslmode=require
ALLOWED_HOSTS=novixa-api.onrender.com
CORS_ALLOWED_ORIGINS=https://novixa-omega.vercel.app
CSRF_TRUSTED_ORIGINS=https://novixa-omega.vercel.app
FRONTEND_URL=https://novixa-omega.vercel.app
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://openrouter.ai/api/v1
AI_DEFAULT_MODEL=gpt-4o-mini
AI_MAX_TOKENS=1024
FREE_AI_REQUEST_LIMIT=5
FREE_AI_MAX_TOKENS=180
MTN_MOMO_NUMBER=670000000
MTN_MOMO_ACCOUNT_NAME=Novixa
ORANGE_MONEY_NUMBER=690000000
ORANGE_MONEY_ACCOUNT_NAME=Novixa
MANUAL_PAYMENT_CURRENCY=usd
TRIAL_DAYS=14
TRIAL_REQUIRES_CARD=False
SETUP_NOTIFICATION_EMAIL=hello@novixa.ai
PUBLIC_ANALYTICS_ENABLED=True
PUBLIC_ANALYTICS_SALT=<long-random-value>
GOOGLE_OAUTH_CLIENT_ID=...
GITHUB_OAUTH_CLIENT_ID=...
GITHUB_OAUTH_CLIENT_SECRET=...
SENTRY_DSN=...
SOCIAL_AUTH_STUB=False
USE_S3=True
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_STORAGE_BUCKET_NAME=novixa-production
AWS_S3_REGION_NAME=us-east-1
AWS_S3_ENDPOINT_URL=...
AWS_S3_CUSTOM_DOMAIN=cdn.example.com
KNOWLEDGE_PROCESS_INLINE=False
REPORTS_PROCESS_INLINE=False
DODO_API_KEY=...
DODO_WEBHOOK_SECRET=whsec_...
DODO_ENVIRONMENT=live_mode
DODO_PRODUCT_STARTER=pdt_...
DODO_PRODUCT_GROWTH=pdt_...
DODO_PRODUCT_SCALE=pdt_...
```

Payments are **USD only** — plan prices and mobile-money requests use USD amounts (no local FX conversion). Public plans are `solo`, `business`, and `agency`; legacy plans stay in the database for existing subscriptions but are hidden from the public catalog and onboarding.

Trial copy comes from the live catalog. Set `TRIAL_REQUIRES_CARD=False` only if your billing flow can actually start a cardless trial; the site shows “No card required” only when the catalog confirms it. Mobile-money labels appear only when `MTN_MOMO_NUMBER` / `ORANGE_MONEY_NUMBER` are configured.

Anonymous public analytics are written to `analytics_public_event` through `POST /api/v1/analytics/events/`. They never include emails, names, phone numbers, free-text messages, or payment references. Prefer `sendBeacon`-compatible payloads and keep `PUBLIC_ANALYTICS_SALT` server-side.

`ALLOWED_HOSTS` defaults in the blueprint; the API also auto-appends Render’s `RENDER_EXTERNAL_HOSTNAME` so health checks pass even if the env var is empty. Blank `CORS_*` / `CSRF_*` values are ignored, and `FRONTEND_URL` is always merged into both. `SECRET_KEY`, Redis URLs, and `JWT_SIGNING_KEY` are provided by the blueprint; `DATABASE_URL` must be the Neon connection string.

4. After first deploy, open the API shell or one-off job and run:

```bash
python manage.py migrate --noinput
python manage.py bootstrap_admin
# or: python manage.py createsuperuser
```

`bootstrap_admin` creates staff superuser `admin@novixa.ai` / `NovixaAdmin2026!` (override with `ADMIN_EMAIL` / `ADMIN_PASSWORD`). Change the password after first login.

`createsuperuser` also sets `is_staff=True`. Admin UI (`/admin` and `/api/v1/admin/*`) requires Django staff — a normal registered user gets **403**. To promote an existing account:

```bash
python manage.py shell -c "from apps.accounts.infrastructure.models import User; u=User.objects.get(email='you@example.com'); u.is_staff=True; u.is_superuser=True; u.save()"
```

Neon supports pgvector; the migration `ai_engine.0001` runs
`CREATE EXTENSION IF NOT EXISTS vector`. If your role cannot create extensions,
run it once in the Neon SQL editor for the branch.

Health check: `GET /api/v1/health/`

### Durable uploaded media

Render container files are ephemeral. Production avatars, organization logos, and uploaded
documents therefore require an S3-compatible bucket (AWS S3, Cloudflare R2, DigitalOcean Spaces,
etc.). Set `USE_S3=True` and the `AWS_*` values above. Keep
`KNOWLEDGE_PROCESS_INLINE=False` / `REPORTS_PROCESS_INLINE=False` only when the Blueprint Celery
worker is running; otherwise set both to `True`.

---

## 2. Frontend on Vercel

Do **not** deploy the Next.js app on Render. Use Vercel only.

| Setting         | Value                   |
| --------------- | ----------------------- |
| Framework       | Next.js                 |
| Root Directory  | `apps/web`              |
| Install Command | default (`npm install`) |
| Build Command   | `npm run build`         |

Root `prepare` skips Husky when `CI` or `VERCEL` is set, so installs do not fail on Vercel.

### Vercel environment variables

```
NEXT_PUBLIC_APP_URL=https://novixa-omega.vercel.app
NEXT_PUBLIC_API_URL=/api/v1
API_PROXY_TARGET=https://novixa-api.onrender.com
NEXT_PUBLIC_APP_NAME=Novixa
NEXT_PUBLIC_GOOGLE_OAUTH_CLIENT_ID=...
NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID=...
```

**ISP / Orange Liberia note:** Lonestar MTN and Orange GSM can load the Vercel frontend, but Orange often cannot reach Render (`*.onrender.com`). The web app therefore calls same-origin `/api/v1` and `/media`; App Router handlers on Vercel proxy those to `API_PROXY_TARGET` over HTTPS (do not use Next rewrites — they forward the Vercel `Host` and trip Django `SECURE_SSL_REDIRECT` into a redirect loop). Do **not** set `NEXT_PUBLIC_API_URL` to the raw Render URL in production.

`API_PROXY_TARGET` is server-only (available to Route Handlers at runtime). After changing these, redeploy the Vercel project.

The Next app sets `skipTrailingSlashRedirect: true` so Django-style `/api/v1/.../` paths are preserved.
Deploy via the Vercel dashboard (import GitHub repo, root `apps/web`) or:

```bash
npx vercel --prod
```

`apps/web/vercel.json` sets the framework hint.

---

## 3. CORS / OAuth checklist

1. Note Render API HTTPS URL (used only as `API_PROXY_TARGET` on Vercel).
2. Note Vercel HTTPS URL (what users and OAuth providers hit).
3. Set Render `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL` to the Vercel URL (still needed for any direct API tooling).
4. Point Google/GitHub OAuth redirect URIs at the Vercel domain (`/auth/callback/google`, `/auth/callback/github`).
5. Smoke test on **both** Lonestar and Orange: register, login, billing, avatar upload. Confirm Network tab shows API calls to `novixa-omega.vercel.app/api/v1/...`, not `onrender.com`.
6. Optional: open `https://novixa-omega.vercel.app/api/v1/health/` — should proxy through to Django.

---

## 4. CI deploy hooks

`.github/workflows/deploy.yml` can POST to:

- `RENDER_API_DEPLOY_HOOK` — rebuild API on Render
- `VERCEL_DEPLOY_HOOK` — optional Vercel deploy hook

Wire these as GitHub Actions secrets.

---

## 5. Security notes

- Never commit `DATABASE_URL`, OAuth secrets, or `SECRET_KEY`.
- Keep `SOCIAL_AUTH_STUB=False` in production.
- See `docs/INTEGRATIONS.md` for OpenAI, Google, GitHub, and 2FA setup.
