# Novixa Deployment Guide

## Environments
- **Web (prod)**: Vercel — `https://www.novixaai.site`
- **API (prod)**: Vercel — `https://novixa-api.vercel.app`
- **DB**: PostgreSQL (Neon production). Local backup: `apps/api/backups/novixa-20261224T233337Z.dump` (gitignored).

## Prerequisites
- Vercel CLI authenticated (`vercel whoami`).
- Python venv at `apps/api/.venv`.
- Node/pnpm for web (`apps/web`).
- Production env vars configured in Vercel (API + web as applicable).

## Backend (Django API) deploy
1. Run tests/lint locally:
   ```bash
   cd apps/api
   DJANGO_SETTINGS_MODULE=config.settings.test .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider
   .venv/bin/ruff check .
   ```
2. Apply production migrations (when safe/additive):
   ```bash
   cd apps/api
   DJANGO_ENV=production .venv/bin/python manage.py migrate --noinput
   ```
3. Deploy API:
   ```bash
   cd apps/api
   vercel deploy --prod --yes
   ```

## Web (Next.js) deploy
```bash
cd apps/web
pnpm typecheck
pnpm lint
pnpm build
vercel deploy --prod --yes
```

## Required/Important Env Vars
- Core: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`/CORS settings.
- AI: `OPENROUTER_API_KEY`, `AI_DEFAULT_MODEL`, `AI_FALLBACK_MODELS`, `AUDIO_TRANSCRIPTION_MODELS`, `AUDIO_SPEECH_MODELS`.
- Billing: `WINLIB_API_KEY` (+ Winlib webhook/merchant config as used).
- Integrations: `META_APP_ID`, `META_APP_SECRET`, Google OAuth credentials, Sentry DSN/auth.
- Frontend: `NEXT_PUBLIC_API_URL=https://novixa-api.vercel.app` (or configured API base).

## Post-deploy Smoke
- Login (`/api/v1/auth/login/`).
- Hit key endpoints for changed module (org-scoped).
- Confirm migrations applied (no pending migration errors).
- Verify no secrets exposed and external integrations return honest unavailable states when unconfigured.

## Rollback / Safety
- Additive migrations only; avoid destructive schema changes.
- Preserve production data; no reset/drop.
- If deploy fails, inspect Vercel build logs and redeploy last known-good commit.
