# Novixa AI — Implementation Roadmap & Audit

_Last updated: 2027-01-02 (commit `3f41698` + `docs/AI_AGENT_ARCHITECTURE.md` refresh)._

## Stack (audited, preserved)

- Frontend: Next.js (App Router) + React + TypeScript + Tailwind, Vercel (`apps/web`)
- Backend: Django 5.1 + DRF modular apps, PostgreSQL (Neon, pgvector), Celery (eager in tests)
- AI: OpenRouter via OpenAI-compatible client (`infrastructure/ai`), model rotation with fall-through
- Voice: OpenRouter audio endpoints (`fish-audio/transcribe-2-pro:free` STT, `fish-audio/s3-pro:free` TTS, configurable env)
- Payments: Winlib (MTN MoMo / Orange Money / Stripe card) + Dodo hosted checkout, USD-only billing, 30-day cardless trial, 10× monthly annual prices, 7-day grace
- Hardening note: pytest must run with `DJANGO_SETTINGS_MODULE=config.settings.test` (pytest.ini defaults to production settings/Neon).

## Phase status vs master spec

| Phase | Scope | Status |
|---|---|---|
| 1 Core SaaS | Multi-tenant orgs, auth/RBAC, workspaces, Command Center, AI provider abstraction, AI employees, documents/RAG, audit, subscriptions | Done (cardless trials, auto-charge on added payment method, cancel/reactivate, honest quotes) |
| 2 Finance & admin | Dashboard, double-entry journals, income/expense, budgets, AR/AP, petty cash, reconciliation, statements, AI Finance tools, approvals | Done; manual FX assumptions (`finance.ExchangeRate`) + report FX conversion/notes + Finance UI rates card |
| 3 AI workforce & automation | Agents (roles/permissions/memory), orchestration, workflow builder/executor with 10 templates, tasks, operations module, unified approvals | Done; composite multi-specialist reports with least-privilege + manager publication approval |
| 4.x Chat continuity | `reasoning_details` preserved/replayed on continued Assistant, Knowledge and Command Center turns; deterministic semantic recall; org-scoped chat history clickable/reopenable | Done (`assistant.0004`, `knowledge.0004`) |
| 4 Business management | CRM, support inbox, HR, projects, document intelligence, analytics | Mostly done; analytics/marketing metrics are real-only with honest empty/unavailable states; customer portal partial |
| 4.x Procurement | PR → approval → PO → GRN → inventory stock-in; RFQ/vendor quotes compare & award; multi-line PR/PO/receiving | Done (`procurement.0002`, `.0003`, `.0004`); additive line models preserve single-line API |
| 4.x Communication center (§17) | Channels, announcements, DMs, read receipts, notifications, secret-protected inbound email/SMS ingestion, AI meeting assistant | Done (`communications.0001`, `.0002`, `meetings.0002`); outbound provider adapters await real credentials |
| 6 Enterprise/regional | Custom roles, org localization (country/base currency/timezone/FY start), manual FX rates | Done (`organizations.0010`, `.0011`); country payroll rules remain future work |
| 5 Integrations marketplace | Connector registry, OAuth where implemented, honest "awaiting configuration" states | Partially done; live Meta posting/ads, Google OAuth verification, Winlib stored-card recurring, Sentry, OpenRouter paid credits remain credential-blocked |

## Known blockers (external credentials, not code)

- OpenRouter credits: audio transcription and image generation return 402 (needs ≥ $0.50 balance); free chat models rate-limit daily. Fallback chains degrade gracefully.
- Meta app review / Business Verification (`META_APP_ID`, `META_APP_SECRET`, Live mode) for live posting and ad insights.
- Sentry DSN/org/project/auth token; Google OAuth verification.
- Outbound email/SMS provider credentials (inbound webhook ingestion is live and secret-protected; no simulated deliveries).
- Winlib has no stored-card/off-session recurring endpoint; mobile-money renewals use real `RENEWAL` intents with honest pending/grace states.

## Documentation (§30 of master spec)

Present: `PRD.md`, `DEPLOYMENT.md`, `INTEGRATIONS.md`, `RUNBOOK.md`, `PRODUCT_ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `AI_AGENT_ARCHITECTURE.md`, `FINANCE_SPECIFICATION.md`, `WORKFLOW_SPECIFICATION.md`, `INTEGRATION_SPECIFICATION.md`, `SECURITY_SPECIFICATION.md`, `TESTING_REPORT.md`, `DEPLOYMENT_GUIDE.md`, this file, `CHANGELOG.md`.

## Migration risk notes

- All schema changes are additive, backward-compatible migrations; no tables dropped, no data resets.
- Production migrations include `assistant.0003/.0004`, `knowledge.0003/.0004`, `procurement.0002/.0003/.0004`, `communications.0001/.0002`, `organizations.0010/.0011`, `meetings.0002`, `reports.0002`, `finance.0002`.
- Pre-existing drift: `ai_engine` embedding field deconstruction differs by environment; harmless on migrate, flagged by `makemigrations --check`.
