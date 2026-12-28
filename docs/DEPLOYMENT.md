# Novixa deployment — Neon (Postgres) + Vercel (API and web)

| Piece                    | Host                                            |
| ------------------------ | ----------------------------------------------- |
| PostgreSQL + pgvector    | **Neon** (database only)                        |
| Django REST API          | **Vercel** Python Function (`apps/api`)         |
| Next.js frontend         | **Vercel** (`apps/web`)                         |

Neon is the system database and nothing else. It does not run Django or Celery
(Neon Functions are JavaScript/TypeScript and are not a full-app host). The
Django API runs as a Vercel Python Function and the Next.js app proxies browser
requests to it through same-origin `/api/v1/*` Route Handlers. **Render is no
longer used for the backend or the database.**

---

## 0. Neon Postgres

1. Create or restore a Neon project/branch (production uses `novixa-main`).
2. Enable required extensions on the branch:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

3. Use the **pooled** connection string for the API's `DATABASE_URL`
   (`ep-xxxx-pooler.<region>.aws.neon.tech`, `sslmode=require`). Serverless
   functions must not hold direct connections open; the pooler multiplexes them.
4. Use the **direct** (non-pooled) host for one-off migrations if the pooler
   rejects a DDL statement.

Never commit `DATABASE_URL`. It is stored as a Vercel environment variable.

---

## 1. Django API on Vercel

The API is its own Vercel project rooted at `apps/api`.

Files that make it deployable:

- `apps/api/requirements.txt` → installs `requirements/production.txt`
- `apps/api/.python-version` → Python 3.12
- `apps/api/vercel.json` → Django framework, install command, function limits
- `apps/api/.vercelignore` → keeps `.env`, `.venv`, caches, and media out of uploads
- `config/settings/base.py` → `SERVERLESS` mode (Vercel sets `VERCEL=1`)

In serverless mode the API automatically:

- uses `LocMemCache` instead of Redis,
- runs Celery tasks inline (`CELERY_TASK_ALWAYS_EAGER`) with an in-memory broker,
- sets `CONN_MAX_AGE=0`, disables server-side cursors, and enforces `sslmode=require`,
- trusts `.vercel.app` hosts plus `VERCEL_URL` / `VERCEL_BRANCH_URL`.

### Create the project and variables

```bash
cd apps/api
vercel link --project novixa-api
```

Required environment variables (Production and Preview):

```
DJANGO_ENV=production
DEBUG=False
SERVERLESS=1
SECRET_KEY=<random>
JWT_SIGNING_KEY=<random>
DATABASE_URL=postgresql://USER:PASSWORD@ep-xxxx-pooler.region.aws.neon.tech/neondb?sslmode=require
ALLOWED_HOSTS=localhost,127.0.0.1,.vercel.app
FRONTEND_URL=https://www.novixaai.site
CORS_ALLOWED_ORIGINS=https://www.novixaai.site
CSRF_TRUSTED_ORIGINS=https://www.novixaai.site
TRIAL_DAYS=30
TRIAL_REQUIRES_CARD=False
```

Optional: `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `AI_DEFAULT_PROVIDER`,
`AI_DEFAULT_MODEL`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`, email settings,
Dodo product IDs, and `SENTRY_DSN`.

`PUBLIC_ANALYTICS_*` variables are safe to expose and must be stored as Config
(not Secret) because Vercel reserves the `PUBLIC_` prefix.

### Migrate and seed Neon

Run these from a machine with the **direct** Neon URL:

```bash
cd apps/api
DATABASE_URL="postgresql://...direct.../neondb?sslmode=require" \
  python manage.py migrate --noinput
DATABASE_URL="..." python manage.py shell -c \
  "from apps.billing.infrastructure.dependencies import get_billing_service; get_billing_service().seed_plans()"
```

Vercel does not run migrations automatically. Run them on every schema change.
Phase 2 requires applying at least `operations.0001_initial` and
`documents.0002_alter_documentjob_job_type` (in addition to earlier apps). From
`apps/api` with production env loaded:

```bash
DJANGO_ENV=production .venv/bin/python manage.py migrate --noinput
```

Post-deploy smoke checks:

- `GET /api/v1/health/` → `status: ok`
- `GET /api/v1/operations/` and `GET /api/v1/approvals/` → 200 for an authenticated workspace user
- Web routes: `/operations`, `/approvals`, `/analytics`, `/marketing`, `/workflows/[id]/builder`

### Meta production variables (required for live posting and ad insights)

Set `META_APP_ID`, `META_APP_SECRET`, `FRONTEND_URL=https://www.novixaai.site`
(redirect URI `https://www.novixaai.site/marketing/callback`), and optionally
`META_CONFIG_ID`, `META_OAUTH_SCOPES`, `META_GRAPH_VERSION`. Meta App
Review/Advanced Access, Live mode, and Business Verification must be completed
in the Meta dashboard before real Pages/Instagram/WhatsApp assets can be used.

### Deploy

```bash
cd apps/api
vercel deploy --prod
```

Health check: `https://<api-project>.vercel.app/api/v1/health/` must return
`{"status":"ok","checks":{"database":"ok","cache":"ok"}}`.

---

## 2. Next.js frontend on Vercel

The frontend is its own Vercel project rooted at `apps/web`.

```bash
cd apps/web
vercel link --project novixa-web
```

Environment variables (Production and Preview):

```
NEXT_PUBLIC_API_URL=/api/v1
API_PROXY_TARGET=https://novixa-api.vercel.app
NEXT_PUBLIC_APP_URL=https://www.novixaai.site
NEXT_PUBLIC_DEMO_MODE=false
```

Browsers only call the frontend origin. `apps/web/src/app/api/v1/[...path]/route.ts`
forwards `/api/v1/*` to `API_PROXY_TARGET` (`https://novixa-api.vercel.app`).
When the API URL changes, update `API_PROXY_TARGET` and redeploy the frontend.

### Deploy

```bash
cd apps/web
vercel deploy --prod
```

---

## 3. What is not on Vercel Functions

Vercel Functions are request-scoped. These need a different service if they
become requirements:

- **Long-running Celery workers / beat.** Serverless mode executes tasks inline;
  long jobs count against the function's `maxDuration` (300s on Hobby).
- **Durable media storage.** Function filesystems are ephemeral. Set `USE_S3=true`
  with S3-compatible credentials (including Neon Object Storage) for avatars,
  logos, and documents.
- **WebSockets.** Django Channels requires an ASGI host with a shared channel
  layer; not configured here.
- **Frequent writes at high concurrency** should use the Neon pooler URL.

---

## 4. Removing Render

`render.yaml` has been deleted. To finish decommissioning the old Render
services, suspend/delete these in the Render dashboard:

- `novixa-api` (web service)
- `novixa-celery` (worker)
- `novixa-redis`
- `novixa-db` (if it still exists)

Nothing in the repository deploys to Render anymore.
