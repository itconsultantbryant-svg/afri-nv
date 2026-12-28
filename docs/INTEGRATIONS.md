# Novixa integrations guide

What to wire for Novixa to run in **local**, **staging**, and **production**.
Missing optional keys usually fall back to stubs; missing **required** infra breaks the product.

| Copy env into         | Role                                |
| --------------------- | ----------------------------------- |
| Monorepo `.env`       | Django API (reads repo-root `.env`) |
| `apps/web/.env.local` | Local Next.js                       |
| Vercel API env        | Production Django API (serverless)  |
| Vercel web env        | Production Next.js                  |

Also see [DEPLOYMENT.md](./DEPLOYMENT.md) for Neon + Vercel hosting.

---

## Priority matrix

| Priority                        | Integration                            | Without it                                               |
| ------------------------------- | -------------------------------------- | -------------------------------------------------------- |
| **Required**                    | PostgreSQL (+ pgvector recommended)    | App will not start / migrate                             |
| **Required**                    | Redis                                  | Cache/Celery URLs fail; jobs unreliable                  |
| **Required (prod web)**         | `API_PROXY_TARGET` on Vercel           | Browser cannot reach API on some ISPs                    |
| **Required (AI features)**      | OpenAI or OpenRouter key               | Assistant, agents, knowledge RAG, marketing AI stub/fail |
| **Strongly recommended (prod)** | Celery worker **or** inline processing | Knowledge/reports stay pending                           |
| **Recommended (prod)**          | Real SMTP                              | Password reset / email verify stay console-only          |
| **Optional**                    | Google / GitHub OAuth                  | Email/password still works; social uses stubs in DEBUG   |
| **Optional**                    | Dodo Payments                          | Card checkout uses local stub session + attach-card      |
| **Optional**                    | MTN / Orange MoMo numbers              | Manual payment instructions empty                        |
| **Optional**                    | Meta Graph / WhatsApp                  | OAuth/posting/ad insights code is implemented but live use needs Meta app credentials, review, and Live mode |
| **Optional**                    | Google / Microsoft calendar OAuth      | Meeting calendar connect returns stub OAuth URLs         |
| **Optional**                    | S3                                     | Local/disk media (fine for small deploys)                |
| **Optional**                    | Sentry                                 | No error telemetry                                       |

---

## 1. Core infrastructure (required)

### PostgreSQL + pgvector

| Variable       | Example                                   |
| -------------- | ----------------------------------------- |
| `DATABASE_URL` | `postgresql://user:pass@host:5432/novixa` |

On Neon Postgres:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

pgvector powers knowledge / RAG embeddings when `USE_PGVECTOR` is enabled.

### Redis

| Variable                | Default / notes |
| ----------------------- | --------------- |
| `REDIS_URL`             | `redis://.../0` |
| `CELERY_BROKER_URL`     | `redis://.../1` |
| `CELERY_RESULT_BACKEND` | `redis://.../2` |
| `CACHE_URL`             | `redis://.../3` |

### App / security

| Variable               | Notes                                                 |
| ---------------------- | ----------------------------------------------------- |
| `SECRET_KEY`           | Long random string in production                      |
| `JWT_SIGNING_KEY`      | Defaults to `SECRET_KEY` if unset                     |
| `FRONTEND_URL`         | Vercel origin, e.g. `https://novixa-omega.vercel.app` |
| `ALLOWED_HOSTS`        | API hostname(s)                                       |
| `CORS_ALLOWED_ORIGINS` | Vercel origin                                         |
| `CSRF_TRUSTED_ORIGINS` | Vercel origin (https)                                 |

### Frontend ↔ API (production)

| Variable                | Where                  | Value                             |
| ----------------------- | ---------------------- | --------------------------------- |
| `NEXT_PUBLIC_API_URL`   | Vercel                 | `/api/v1` (same-origin)           |
| `API_PROXY_TARGET`      | Vercel **server-only** | `https://novixa-api.vercel.app` |
| `NEXT_PUBLIC_APP_URL`   | Vercel                 | Public site URL                   |
| `NEXT_PUBLIC_DEMO_MODE` | Vercel                 | `false`                           |

Browsers call the frontend origin only. The Next.js `/api/v1/*` Route Handler proxies to `API_PROXY_TARGET` (`https://novixa-api.vercel.app`).

---

## 2. AI / LLM (required for AI product surfaces)

Powers: Assistant, Agents, Knowledge chat/RAG, Marketing copy, Documents Ask AI, Support AI draft, Reports narrative.

| Variable                | Required        | Notes                                       |
| ----------------------- | --------------- | ------------------------------------------- |
| `OPENAI_API_KEY`        | Yes for live AI | OpenAI `sk-...` or OpenRouter `sk-or-...`   |
| `OPENAI_BASE_URL`       | For OpenRouter  | `https://openrouter.ai/api/v1`              |
| `AI_DEFAULT_PROVIDER`   | No              | `openai`                                    |
| `AI_DEFAULT_MODEL`      | No              | `meta/muse-ember-1.1:free`                   |
| `AI_FALLBACK_MODELS`    | No              | `scaledown/toolcall:free` (rotates in)       |
| `AI_MAX_TOKENS`         | No              | Default `3000`; reasoning shares this budget |
| `AI_REASONING_EFFORT`   | No              | `low` (reasoning models)                    |
| `FREE_AI_REQUEST_LIMIT` | No              | Free-plan monthly chat cap (default `5`)    |
| `FREE_AI_MAX_TOKENS`    | No              | Free-plan completion cap                    |
| `EMBEDDING_MODEL`       | No              | `text-embedding-3-small`                    |
| `EMBEDDING_DIMENSIONS`  | No              | `1536`                                      |
| `ANTHROPIC_API_KEY`     | No              | Optional alternate provider                 |

### OpenRouter

1. Create key → https://openrouter.ai/keys
2. Add credits → https://openrouter.ai/settings/credits
3. Set:

```
OPENAI_API_KEY=sk-or-...
OPENAI_BASE_URL=https://openrouter.ai/api/v1
AI_DEFAULT_MODEL=meta/muse-ember-1.1:free
AI_FALLBACK_MODELS=scaledown/toolcall:free
AI_MAX_TOKENS=3000
AI_REASONING_EFFORT=low
```

The two models rotate: each request starts with the next model in the list and
fails over to the other. Tool-only models (e.g. `scaledown/toolcall:free`) are
skipped when the request has no tools, and a reply with no visible text falls
through to the next model.

### OpenAI platform

1. Billing + credits → https://platform.openai.com/settings/organization/billing
2. API key → https://platform.openai.com/api-keys
3. Ensure chat + embeddings models are enabled.

**Never** put LLM keys in `NEXT_PUBLIC_*`.

### Verify

```bash
cd apps/api && . .venv/bin/activate
python -c "import django,os; os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings'); django.setup(); from infrastructure.ai.llm import get_llm_service; print(get_llm_service().complete('Say OK'))"
```

---

## 3. Authentication

### Email / password + JWT

Works with only `SECRET_KEY` / `JWT_SIGNING_KEY`. No third party required.

### Two-factor (TOTP)

Built-in (no external SaaS). Settings → Security:

| Step         | Endpoint                                               |
| ------------ | ------------------------------------------------------ |
| Setup        | `POST /api/v1/auth/2fa/setup/`                         |
| Confirm      | `POST /api/v1/auth/2fa/confirm/` `{ code }`            |
| Disable      | `POST /api/v1/auth/2fa/disable/` `{ password, code }`  |
| Login verify | `POST /api/v1/auth/2fa/verify/` `{ temp_token, code }` |

Scan otpauth URI with Google Authenticator / 1Password / Authy.

### Google Sign-In

| Variable                             | Where                       |
| ------------------------------------ | --------------------------- |
| `GOOGLE_OAUTH_CLIENT_ID`             | API                         |
| `GOOGLE_OAUTH_CLIENT_SECRET`         | API (optional with PKCE)    |
| `NEXT_PUBLIC_GOOGLE_CLIENT_ID`       | Web (same client ID)        |
| `FRONTEND_URL`                       | API                         |

**Setup**

1. Google Cloud Console → Credentials → OAuth client (Web).
2. Authorized JavaScript origins:
   - `http://localhost:3000`
   - `https://www.novixaai.site` (canonical production origin)
   - `https://novixaai.site` (apex alias, if used)
3. Authorized redirect URIs:
   - `http://localhost:3000/auth/callback/google`
   - `https://www.novixaai.site/auth/callback/google`
4. Configure OAuth consent screen.

The login page starts Google OAuth with PKCE (`response_type=code`); the API
exchanges the code and verifies Google's ID token server-side at
`POST /api/v1/auth/social/google/`. The redirect URI must match the console
entry exactly (scheme, host, path, no trailing slash). Without credentials the
button is disabled and the API returns `503 oauth_not_configured`.

### GitHub Sign-In

| Variable                     | Where                                             |
| ---------------------------- | ------------------------------------------------- |
| `GITHUB_OAUTH_CLIENT_ID`     | API + `NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID` on web |
| `GITHUB_OAUTH_CLIENT_SECRET` | API **only** (never public)                       |

**Setup**

1. GitHub → Developer settings → OAuth Apps.
2. Callback:
   - `http://localhost:3000/auth/callback/github`
   - `https://<vercel>/auth/callback/github`

---

## 4. Billing & payments

Payments are **USD only**.

### Card / trial (Dodo)

- `DODO_API_KEY`: empty enables local stub checkout.
- `DODO_WEBHOOK_SECRET`: Standard Webhooks signing secret (`whsec_...`).
- `DODO_ENVIRONMENT`: `test_mode` or `live_mode`.
- `DODO_PRODUCT_STARTER`, `DODO_PRODUCT_PRO`, `DODO_PRODUCT_BUSINESS`: recurring Dodo product IDs.

**Flow today**

1. User starts plan → API creates a pending subscription and hosted checkout URL.
2. Stub mode redirects to in-app checkout page and attaches a card reference.
3. Live mode activates the trial only after a signed Dodo success webhook confirms payment.
4. Dodo renews the recurring subscription after the trial; signed webhooks update Novixa access.

To go live: create recurring products in Dodo, configure the product IDs, register
`/api/v1/billing/webhooks/dodo/`, and set the API and webhook keys.

### Manual mobile money (MTN / Orange)

Shown as “Pay with MoMo instead” instructions (admin approval flow).

| Variable                    | Example              |
| --------------------------- | -------------------- |
| `MTN_MOMO_NUMBER`           | Business MoMo number |
| `MTN_MOMO_ACCOUNT_NAME`     | `Novixa`             |
| `ORANGE_MONEY_NUMBER`       | Orange Money number  |
| `ORANGE_MONEY_ACCOUNT_NAME` | `Novixa`             |
| `MANUAL_PAYMENT_CURRENCY`   | `usd` (forced)       |

### Online mobile money & cards (WinAggregator / Winlib)

Winlib collects MTN MoMo, Orange Money, and card payments in Liberia.

| Variable               | Purpose                                            |
| ---------------------- | -------------------------------------------------- |
| `WINLIB_API_KEY`       | Server-side merchant key (`wk_test_…` / `wk_live_…`) |
| `WINLIB_BASE_URL`      | Defaults to `https://winaggregator.com/api/v1`      |
| `WINLIB_WEBHOOK_SECRET` | Signing secret from the Winlib dashboard webhook    |

**Flow**

1. An owner/admin picks a plan in Billing → “Pay with mobile money”.
2. API `POST /api/v1/billing/payments/` creates a `PaymentIntent` and calls Winlib
   `POST /payments` with an `Idempotency-Key` (the intent reference).
3. The customer approves the prompt on their phone. The web polls
   `GET /api/v1/billing/payments/{id}/`, which refreshes the provider status.
4. On `collection.succeeded` (poll or webhook) the subscription becomes active and
   the invoice + receipt are issued. Failed payments never activate the plan.

**Webhook**: register `https://<api-host>/api/v1/billing/webhooks/winlib/` in the
Winlib dashboard and copy its signing secret to `WINLIB_WEBHOOK_SECRET`. Deliveries
carry `X-Winlib-Timestamp`, `X-Winlib-Signature` (hex HMAC-SHA256 of
`timestamp + "." + raw body`), and `X-Winlib-Delivery`; stale (>5 min) or unsigned
deliveries are rejected. Registering webhooks needs a dashboard session, so this is
a one-time manual step.

Client: `apps/api/infrastructure/external/winlib.py`. Docs:
<https://winaggregator.com/#/docs> (OpenAPI: `/api/v1/openapi.json`).

### Phone OTP sign-in (SMS)

`POST /api/v1/auth/phone/request-otp/` sends a 6-digit code through Winlib SMS;
`POST /api/v1/auth/phone/verify-otp/` verifies it, creates the account on first
use (`<phone>@phone.novixa.ai` placeholder email, linked by `User.phone`), ensures
the default organization, and returns the same session payload as password login.

| Variable                       | Default | Purpose                              |
| ------------------------------ | ------- | ------------------------------------ |
| `WINLIB_SMS_SENDER_ID`         | empty   | Optional SMS sender ID (≤10 chars)   |
| `OTP_CODE_TTL_SECONDS`         | `600`   | Code lifetime                        |
| `OTP_MAX_ATTEMPTS`             | `5`     | Wrong-code attempts before lockout   |
| `OTP_RESEND_COOLDOWN_SECONDS`  | `60`    | Minimum gap between sends per phone  |
| `OTP_SEND_LIMIT`               | `3`     | Sends allowed per phone per window   |
| `OTP_SEND_WINDOW_SECONDS`      | `900`   | Rate-limit window                    |

Codes are stored hashed (Django password hasher), single-use, and never
returned by the API. SMS is sent with the merchant key from `WINLIB_API_KEY`.

---

## 5. Marketing — Facebook / Instagram / WhatsApp (Meta)

| Variable                        | Purpose                                                      |
| ------------------------------- | ------------------------------------------------------------ |
| `META_APP_ID`                   | Meta app ID for "Connect Meta / WhatsApp" OAuth sign-in      |
| `META_APP_SECRET`               | Meta app secret (server-side only)                           |
| `META_OAUTH_REDIRECT_URI`       | Optional override; defaults to `<FRONTEND_URL>/marketing/callback` |
| `META_CONFIG_ID`                | Optional Meta Login configuration ID                         |
| `META_OAUTH_SCOPES`             | Optional comma-separated override of requested permissions   |
| `META_GRAPH_ACCESS_TOKEN`       | Optional fallback token for advanced manual connect          |
| `META_GRAPH_VERSION`            | Graph API version (default `v27.0`; override when Meta upgrades) |
| `META_WHATSAPP_PHONE_NUMBER_ID` | Optional default WhatsApp phone number ID (env fallback)     |
| `META_WHATSAPP_DEFAULT_TO`      | Optional fallback E.164 recipient when none is entered       |

**Behavior**

- **Connect Meta / WhatsApp:** signed-state OAuth start (`/marketing/social/meta/connect/`) and callback (`/marketing/social/meta/callback/`) exchange the code for a long-lived user token, discover Facebook Pages, linked Instagram Business accounts, and WhatsApp Business phone numbers, encrypt every token at rest, and upsert `SocialConnection` rows. No assets are fabricated if discovery finds none.
- **Advanced manual connect:** requires a real Page/Instagram/WhatsApp asset ID and token; the API validates the asset through Graph and rejects `stub*`/`tok_*` placeholders.
- **Publish:** decrypts the stored token and calls Graph page feed, Instagram media publish (public image URL required), or WhatsApp Cloud messages (recipient required). Missing connections or provider errors are reported per channel; publishing is never simulated or marked successful without a real Graph response.
- **Facebook ad metrics:** create/schedule ads with AI captions, optionally link a Meta Ads Manager ad ID via the inline field or `PATCH /marketing/facebook/ads/<id>/`. `POST /marketing/facebook/ads/<id>/metrics/` calls Meta Graph insights with the connected Facebook token and default `ads_read` permission. If credentials/permission/ad ID are missing or Meta returns an error, the API returns `available: false` with a reason and keeps existing metrics unchanged; the UI marks the ad “Not synced” or “Metrics unavailable” and never shows fabricated zeroes.
- **Unconfigured deployment:** the Marketing Studio shows which `META_*` app settings are missing instead of sending users to a broken Meta dialog.

**Live Meta checklist**

1. Create a Meta Developer App with Facebook Login and WhatsApp products.
2. Add the redirect URI `<FRONTEND_URL>/marketing/callback` (e.g. `https://www.novixaai.site/marketing/callback`) in Facebook Login settings and request `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `whatsapp_business_messaging`, `whatsapp_business_management`, `business_management`, and `ads_read` (subject to Meta app review / business verification and Advanced Access).
3. Set `META_APP_ID` and `META_APP_SECRET` on the API deployment, and keep `FRONTEND_URL` matching the web origin.
4. Connect a Facebook Page linked to an Instagram Business account and/or a WhatsApp Business phone number via Marketing → Social connect.
5. For WhatsApp outbound text: Meta only allows free-form text inside the 24-hour customer service window; use approved templates outside it.

Client: `apps/api/infrastructure/external/meta_graph.py`.

---

## 6. Meetings (Google Meet / Teams / Zoom / Calendar)

| Variable                        | Purpose                               |
| ------------------------------- | ------------------------------------- |
| `GOOGLE_CALENDAR_CLIENT_ID`     | Google Calendar OAuth (optional)      |
| `GOOGLE_CALENDAR_CLIENT_SECRET` | Google Calendar secret                |
| `MICROSOFT_CLIENT_ID`           | Microsoft / Teams calendar (optional) |

**Current behavior**

- Creating a meeting with Meet / Zoom / Teams / in-app (`novixa`) generates a **stub join URL** shaped like the provider.
- Calendar “Connect” returns a stub OAuth URL unless real client IDs are configured and a full OAuth callback is implemented.

To go fully live: implement provider OAuth callbacks and call Google Calendar / Microsoft Graph / Zoom APIs to create real events and meeting rooms.

---

## 7. Knowledge & reports background processing

| Variable                   | Default                       | Notes                                                        |
| -------------------------- | ----------------------------- | ------------------------------------------------------------ |
| `KNOWLEDGE_PROCESS_INLINE` | `True`                        | Process uploads in the web request (no Celery worker needed) |
| `REPORTS_PROCESS_INLINE`   | `True`                        | Same for report generation                                   |
| `CELERY_TASK_ALWAYS_EAGER` | `True` in local `development` | Forces all Celery tasks inline                               |

**Production recommendation**

- Small deploy / no worker: leave `KNOWLEDGE_PROCESS_INLINE=True` and `REPORTS_PROCESS_INLINE=True`.
- Dedicated `novixa-celery` worker: set both to `False` so jobs run on the worker (avoids long HTTP requests).

Upload / generate still need a working LLM + embeddings for useful RAG/report content.

---

## 8. Email (recommended in production)

| Variable                                  | Notes                                               |
| ----------------------------------------- | --------------------------------------------------- |
| `EMAIL_BACKEND`                           | Prod: `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST`                              | e.g. `smtp.sendgrid.net` / SES / Mailgun            |
| `EMAIL_PORT`                              | `587`                                               |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Provider credentials                                |
| `DEFAULT_FROM_EMAIL`                      | `noreply@yourdomain.com`                            |

Used for password reset and email verification. Development uses console backend.

---

## 9. File storage (optional)

| Variable                                      | Notes                        |
| --------------------------------------------- | ---------------------------- |
| `USE_S3`                                      | `False` → local `MEDIA_ROOT` |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | S3 or compatible             |
| `AWS_STORAGE_BUCKET_NAME`                     | Bucket                       |
| `AWS_S3_REGION_NAME`                          | e.g. `us-east-1`             |
| `AWS_S3_ENDPOINT_URL`                         | Optional (R2, MinIO, etc.)   |

Knowledge documents and avatars use default storage. Vercel Functions have an ephemeral filesystem — use S3 (or Neon Object Storage) for durable uploads in production.

---

## 10. Observability (optional)

| Variable             | Notes                        |
| -------------------- | ---------------------------- |
| `SENTRY_DSN`         | API Sentry project           |
| `SENTRY_ENVIRONMENT` | `production` / `development` |
| `LOG_LEVEL`          | `INFO` / `DEBUG`             |

---

## 11. Admin bootstrap

After migrate on a fresh API:

```bash
python manage.py bootstrap_admin
# Set ADMIN_EMAIL and a strong ADMIN_PASSWORD before running bootstrap_admin.
```

Change the password immediately. Platform admin routes require `is_staff=True`.

---

## Environment cheat sheet (production)

### Vercel API (Django)

```
FRONTEND_URL=https://novixa-omega.vercel.app
CORS_ALLOWED_ORIGINS=https://novixa-omega.vercel.app
CSRF_TRUSTED_ORIGINS=https://novixa-omega.vercel.app
OPENAI_API_KEY=...
OPENAI_BASE_URL=https://openrouter.ai/api/v1
AI_DEFAULT_MODEL=meta/muse-ember-1.1:free
AI_FALLBACK_MODELS=scaledown/toolcall:free
GOOGLE_OAUTH_CLIENT_ID=...
GOOGLE_OAUTH_CLIENT_SECRET=...
GITHUB_OAUTH_CLIENT_ID=...
GITHUB_OAUTH_CLIENT_SECRET=...
MTN_MOMO_NUMBER=...
MTN_MOMO_ACCOUNT_NAME=Novixa
ORANGE_MONEY_NUMBER=...
ORANGE_MONEY_ACCOUNT_NAME=Novixa
DODO_API_KEY=                 # optional until live cards
DODO_WEBHOOK_SECRET=
DODO_ENVIRONMENT=live_mode
DODO_PRODUCT_STARTER=
DODO_PRODUCT_PRO=
DODO_PRODUCT_BUSINESS=
META_GRAPH_ACCESS_TOKEN=      # optional until live social
META_WHATSAPP_PHONE_NUMBER_ID=
META_WHATSAPP_DEFAULT_TO=
USE_S3=True
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_STORAGE_BUCKET_NAME=novixa-production
AWS_S3_ENDPOINT_URL=          # required for R2/Spaces; omit for AWS S3
AWS_S3_CUSTOM_DOMAIN=        # optional CDN/public bucket domain
KNOWLEDGE_PROCESS_INLINE=True
REPORTS_PROCESS_INLINE=True
SENTRY_DSN=
```

### Vercel web (Next.js)

```
NEXT_PUBLIC_APP_URL=https://novixa-omega.vercel.app
NEXT_PUBLIC_API_URL=/api/v1
API_PROXY_TARGET=https://novixa-api.vercel.app
NEXT_PUBLIC_APP_NAME=Novixa
NEXT_PUBLIC_GOOGLE_CLIENT_ID=...
NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID=...
NEXT_PUBLIC_DEMO_MODE=false
```

---

## Smoke checklist after wiring

1. `GET /api/v1/health/` (via Vercel proxy).
2. Register / login; confirm redirect to the 14-day trial step.
3. Choose a plan, attach a card, complete the business profile, and upload a logo.
4. Confirm dashboard access remains blocked until onboarding is complete.
5. Settings → enable 2FA with an authenticator app.
6. Knowledge → upload a file → status becomes `ready`.
7. Marketing → connect Facebook/WhatsApp (stub or live token).
8. Marketing → Facebook ads → link Meta ad ID → Refresh metrics (live values or honest unavailable message).
9. Meetings → create Meet/Zoom/Teams meeting → join URL present.
10. Reports → generate a report → content appears.
11. CRM → create a company (organization must be selected).
12. Business Operations → create a department/asset/license/contract/objective; `GET /api/v1/operations/` and `GET /api/v1/approvals/` return scoped real records.
13. Approvals → unified queue lists finance/HR/procurement/AI items; a different owner/admin/approver can decide a pending item (maker–checker blocks self-approval).

Ignore browser console noise from extensions (Quillbot, Grammarly, `Receiving end does not exist`).
