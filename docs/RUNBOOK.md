# Novixa Operations Runbook

Production endpoints:

- Web: `https://www.novixaai.site`
- API: `https://novixa-api.vercel.app` (health: `/api/v1/health/`)

## 1. Scheduled jobs (Vercel Cron)

Vercel serverless functions do not run Celery workers or beat. Scheduled work is
triggered by one authenticated endpoint, configured in `apps/api/vercel.json`:

```json
{ "crons": [{ "path": "/api/v1/internal/cron/", "schedule": "0 6 * * *" }] }
```

Vercel Hobby accounts reject sub-daily cron expressions, so the checked-in
schedule runs daily at 06:00 UTC. For hourly/denser cadence, trigger the endpoint
from an external scheduler (the jobs are idempotent) or upgrade the Vercel plan
and switch the schedule to `0 * * * *`.

Set `CRON_SECRET` in the API project's Vercel environment variables (Production
and Preview). The endpoint returns `503` when the secret is unset and `401` on a
wrong/missing `Authorization: Bearer <secret>` header.

Jobs run in this order and are isolated from each other (one failure never stops
the rest):

| Job                         | What it does                                                                                         |
| --------------------------- | ---------------------------------------------------------------------------------------------------- |
| `charge_expired_trials`     | Auto-charges saved cards when a trial ends (provider-dependent).                                     |
| `billing_renewal_reminders` | In-app reminder to owners/admins at 7, 3 and 1 days before trial end or renewal; deduped per bucket. |
| `billing_renewals`          | Renews due subscriptions (real Winlib renewal intents when possible), moves failures/manual plans to `past_due` with grace, and cancels after grace expiry. |
| `meeting_reminders`         | Delivers due meeting reminders as notifications (and email for email-channel reminders).             |
| `report_schedules`          | Generates reports for due report schedules and notifies owners/admins.                               |
| `workflow_schedules`        | Starts active workflows with a due `schedule` trigger node.                                          |

Manual trigger:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" \
  "https://novixa-api.vercel.app/api/v1/internal/cron/"
# Single job:
curl -X POST -H "Authorization: Bearer $CRON_SECRET" \
  "https://novixa-api.vercel.app/api/v1/internal/cron/?job=workflow_schedules"
```

The workflow/report/reminder jobs are idempotent, so extra calls from an
external scheduler are safe.

## 2. Database backups

Backups are real PostgreSQL custom-format dumps created with `pg_dump`
(`--format=custom --compress=6 --no-owner --no-acl`) and a SHA-256 sidecar.

Requirements: PostgreSQL client tools (`pg_dump`, `pg_restore`) whose major
version is **at least the server's major version** (Neon currently reports
PostgreSQL 18.7, so use PostgreSQL 18 client tools; older clients fail with
`server version mismatch`), and access to the production `DATABASE_URL`. If the
client binaries are not on `PATH`, point `PG_DUMP_BIN` and `PG_RESTORE_BIN` at
them (for example the `postgresql@18` package on macOS, or
`postgresql-client-18` on Debian/Ubuntu CI runners). The Vercel serverless
runtime does not ship `pg_dump` and has an ephemeral filesystem, so run backups
from a trusted workstation or CI runner:

```bash
cd apps/api
export DATABASE_URL="postgresql://...neon.../novixa?sslmode=require"
.venv/bin/python manage.py backup_database --triggered-by ops@novixaai.site
# optional: --output-dir /secure/backups --no-record
```

The command writes `<BACKUP_DIR>/novixa-<UTC timestamp>.dump` plus `.dump.sha256`,
inserts a completed `BackupRecord` (path, size, SHA-256, duration), and writes a
`backup.completed` audit log. `BACKUP_DIR` defaults to `apps/api/backups` (ignored
by git). After writing, copy the dump and `.dump.sha256` offsite (encrypted
object storage / password manager) — Neon point-in-time history is not a
substitute for an independent copy.

The in-app **Security → Trigger backup** button calls the same pipeline. In the
serverless runtime without `pg_dump` it records the attempt as `failed` with the
error in metadata (it never reports a fake success).

### Verify a backup

```bash
cd apps/api
.venv/bin/python manage.py verify_backup --latest
.venv/bin/python manage.py verify_backup /secure/backups/novixa-....dump
```

Verification checks that the file exists and is non-empty, matches its sidecar
and (when provided) recorded SHA-256, and that `pg_restore --list` can read the
archive with at least one table-of-contents entry. Run a restore drill monthly
against a scratch database.

### Restore a backup (destructive)

1. Announce a maintenance window and pause writes (scale the web/API to zero or
   enable a maintenance page) so no new data is written to the target.
2. Prefer restoring into a fresh Neon branch/database first:
   ```bash
   cd apps/api
   .venv/bin/python manage.py restore_database --backup-id <uuid> \
     --target-url "postgresql://...scratch..." --confirm
   ```
3. Validate the scratch database:
   ```bash
   DATABASE_URL="postgresql://...scratch..." .venv/bin/python manage.py migrate --check
   DATABASE_URL="postgresql://...scratch..." .venv/bin/python manage.py check
   # smoke test /api/v1/health/ and sign in
   ```
4. Only then restore into production (requires `--confirm`; the command checks
   the recorded SHA-256 before running `pg_restore --clean --if-exists
--no-owner --single-transaction --exit-on-error`):
   ```bash
   .venv/bin/python manage.py restore_database --backup-id <uuid> --confirm \
     --actor ops@novixaai.site
   ```
5. Run `python manage.py migrate --check`, verify `/api/v1/health/` and a sign-in,
   re-enable traffic, and record the incident/restore in the audit log
   (`backup.restored` / `backup.restore_failed`).

Notes:

- `restore_database` refuses to run without `--confirm`.
- It verifies the dump checksum and TOC before touching the target.
- If the target has objects not present in the dump, restore into a clean database
  rather than relying on `--clean`.
- For point-in-time recovery between dumps, use Neon's PITR/restore branch, then
  create a fresh dump with `backup_database`.

## 3. Error monitoring (Sentry)

API (`apps/api/config/settings/production.py`) initializes Sentry when
`SENTRY_DSN` is set. Set these in Vercel (API project):

- `SENTRY_DSN`
- `SENTRY_ENVIRONMENT=production`
- `SENTRY_TRACES_SAMPLE_RATE` (default `0.1`)

Web (`apps/web/instrumentation*.ts`, `sentry.*.config.ts`, `next.config.ts`) uses
`@sentry/nextjs`:

- `NEXT_PUBLIC_SENTRY_DSN` (browser + server fallback)
- `SENTRY_DSN` (server/edge)
- `SENTRY_ENVIRONMENT` / `NEXT_PUBLIC_VERCEL_ENV`
- `NEXT_PUBLIC_SENTRY_TRACES_SAMPLE_RATE` / `SENTRY_TRACES_SAMPLE_RATE`
- `SENTRY_ORG`, `SENTRY_PROJECT`, `SENTRY_AUTH_TOKEN` (optional; enables source
  map upload at build time)

Without a DSN the SDK is not initialized; the app runs normally.

Security status (`GET /api/v1/security/status/`) reports `sentry_configured`
based on the API `SENTRY_DSN` and the last completed backup.

## 4. Uptime monitoring

`.github/workflows/uptime.yml` probes every 15 minutes via
`scripts/uptime-check.mjs`:

- API: `GET https://novixa-api.vercel.app/api/v1/health/` expecting HTTP 200,
  `status: "ok"`, and `checks.database: "ok"`.
- Web: `GET https://www.novixaai.site/` expecting HTTP 200.

Set an optional repository secret `UPTIME_ALERT_WEBHOOK_URL` (Slack/Discord/generic
JSON webhook) to receive failure alerts. Override targets with repository
variables `UPTIME_API_HEALTH_URL` / `UPTIME_WEB_URL`. Local run:

```bash
node scripts/uptime-check.mjs
```

## 5. Prompt-injection guardrails

External content (knowledge chunks, Gmail messages, uploaded documents, support
tickets, CRM activities, workflow contexts) is wrapped in
`<untrusted_data source="...">…</untrusted_data>` via
`apps/api/infrastructure/ai/guardrails.py`, forged `<system>`/`<assistant>`/
`<user>`/`<tool>`/`<untrusted_data>` tags are neutralized, and every system prompt
for these paths appends the data-only security rule. When adding a new AI prompt
that includes third-party text, wrap it with `wrap_untrusted` and append
`with_untrusted_data_instruction(system)`.

## 6. Deploy checklist

1. API:
   ```bash
   cd apps/api
   .venv/bin/python manage.py migrate
   cd ../..
   git push fork deploy/neon-vercel
   cd apps/api && npx vercel --prod --yes
   ```
2. Web:
   ```bash
   cd apps/web && npx vercel --prod --yes
   ```
3. Confirm Vercel env vars: `CRON_SECRET`, `INVITATION_EXPIRY_DAYS` (default 7),
   Sentry DSNs as above.
4. Smoke checks:
   - `curl https://novixa-api.vercel.app/api/v1/health/`
   - `curl -H "Authorization: Bearer $CRON_SECRET" https://novixa-api.vercel.app/api/v1/internal/cron/?job=meeting_reminders`
   - Create an invitation in **Settings → Team**, open the link in a logged-in
     browser with the matching email, and confirm the workspace appears.
   - `node scripts/uptime-check.mjs`

## 7. RBAC, maker-checker & billing operations

- Organisation roles: `owner`, `admin`, `member`, `accountant`, `approver`,
  `viewer`. Accountant records finance data, Approver decides maker-checker
  requests, Viewer is read-only; only owners/admins manage staff and billing.
- Maker-checker is **enabled by default**. Owners/admins can auto-approve up to
  the configured USD limit (default `1000.00`); accountants/members always queue.
  Approvers (or a different owner/admin) decide requests in Approvals; self
  approval is blocked and audited.
- Finance controls live in **Settings → Finance controls** (`GET/PATCH
  /api/v1/finance/settings/?organization_id=...`). Only owner/admin can change
  them; changes are written to the finance audit log.
- Annual plans: `solo_annual` ($190/yr), `business_annual` ($490/yr),
  `agency_annual` ($990/yr), interval `year` (10× monthly, two months free).
- Grace period is configured with `BILLING_GRACE_PERIOD_DAYS` (default `7`).
  `billing_renewals` should run at least daily (the checked-in Vercel cron runs
  all jobs daily; an external scheduler can call `?job=billing_renewals` more
  often). `past_due` subscriptions remain entitled until `grace_period_ends_at`.
- Deploy migrations `organizations.0009_membership_roles` and
  `billing.0009_subscription_grace_renewals` before serving the new API code.

## 8. Known limitations / pending approvals

- Winlib renewal collections depend on the provider allowing stored-method or
  repeat mobile-money collection; when prerequisites are missing the job moves
  the subscription to `past_due` with a grace window instead of faking a charge.
  Pending renewals are refreshed each job run and activate on confirmed payment.
- Google Calendar/Gmail OAuth consent is still in Testing mode; add test users or
  complete verification (Calendar ~1–4 weeks; Gmail restricted scopes require
  CASA). Zoom is removed from the product scope; meetings use Google Meet.
