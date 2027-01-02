# Novixa AI — Implementation Roadmap & Audit

_Last updated: 2027-01-01 (commit `1b1c855` + procurement PO/GRN slice)._

## Stack (audited, preserved)

- Frontend: Next.js (App Router) + React + TypeScript + Tailwind, Vercel (`apps/web`)
- Backend: Django 5.1 + DRF modular apps, PostgreSQL (Neon, pgvector), Celery (eager in tests)
- AI: OpenRouter via OpenAI-compatible client (`infrastructure/ai`), model rotation with fall-through
- Voice: OpenRouter audio endpoints (fish-audio STT/TTS, model lists tried in order)
- Payments: Dodo (cards, stub when unconfigured) + Winlib (MTN MoMo / Orange Money / Stripe card), USD billing, manual-payment review path
- Hardening note: pytest must run with `DJANGO_SETTINGS_MODULE=config.settings.test` (pytest.ini defaults to production settings/Neon).

## Phase status vs master spec

| Phase | Scope | Status |
|---|---|---|
| 1 Core SaaS | Multi-tenant orgs, auth/RBAC, workspaces, Command Center, AI provider abstraction, AI employees, documents/RAG, audit, subscriptions | Done (with honest-quote fixes for billing/chat/voice in Dec 2026) |
| 2 Finance & admin | Dashboard, double-entry journals, income/expense, budgets, AR/AP, petty cash, reconciliation, statements, AI Finance tools, approvals | Done |
| 3 AI workforce & automation | Agents (roles/permissions/memory), orchestration, workflow builder/executor, tasks, operations module | Done (single-agent routing + orchestrator fallback; specialist fan-out composite reports with least-privilege + manager publication approval shipped Jan 2027) |
| 4.x Chat continuity | OpenRouter `reasoning_details` preserved/replayed on continued Assistant, Knowledge, and Command Center turns; semantic relevance recall for related prior org conversations/turns | Done Jan 2027 (migrations `assistant.0004`, `knowledge.0004`; deterministic token-overlap ranking, no fabricated context) |
| 4 Business management | CRM, support inbox, HR, projects, document intelligence, analytics | Mostly done; gaps: email/WhatsApp channels are manual-review only until provider credentials land; customer portal partial |
| 4.x Procurement completion | Purchase requests → approvals → **purchase orders → goods receipts (GRN) → stock-in** | Done Jan 2027. RFQ/quote compare/award + vendor-master FK link added (see changelog). Still future: multi-line PR/PO, richer receiving. |
| 5 Integrations marketplace | Connector registry, OAuth where implemented, honest "awaiting configuration" states | Partially done; live Meta posting/ads, Google OAuth verification, Winlib stored-card renewal, and OpenRouter paid credits remain credential-blocked |
| 6 Enterprise/regional | Custom roles, multi-currency org base currency + FX, country payroll rules | Not started — org model has no country/currency/timezone/financial-year fields yet
| 4.x Communication center (§17) | Channels (announcements/general/department), DMs, read receipts, notifications, meetings link | Done Jan 2027 (apps.communications). AI meeting assistant shipped Jan 2027 (agenda/minutes/action-items + task conversion). Still future: email/SMS channel ingestion into Communications |

## Known blockers (external credentials, not code)

- OpenRouter credits: audio transcription returns 402 (needs ≥ $0.50 balance); image generation 402; free chat models rate-limit daily. Fallback chains degrade gracefully.
- Meta app review / Business Verification for live posting and ad insights.
- Sentry DSN/org/project; Google OAuth verification.

## Documentation debt (§30 of master spec)

Existing: `PRD.md`, `DEPLOYMENT.md`, `INTEGRATIONS.md`, `RUNBOOK.md`, this file, `CHANGELOG.md`.
Still to author from the real codebase: `PRODUCT_ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `AI_AGENT_ARCHITECTURE.md`, `FINANCE_SPECIFICATION.md`, `WORKFLOW_SPECIFICATION.md`, `INTEGRATION_SPECIFICATION.md`, `SECURITY_SPECIFICATION.md`, `TESTING_REPORT.md`, `DEPLOYMENT_GUIDE.md`.

## Migration risk notes

- All schema changes are additive, backward-compatible migrations; no tables dropped, no data resets.
- Newer migrations: `assistant.0003`, `knowledge.0003` (chat history metadata), `procurement.0002` (PO/GRN).
- Pre-existing drift: `ai_engine` embedding field deconstruction differs by environment; harmless on migrate, flagged by `makemigrations --check`.
