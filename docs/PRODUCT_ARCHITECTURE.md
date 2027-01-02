# Novixa Product Architecture

## Purpose
Novixa is a multi-tenant AI-BOS (AI Business Operating System) for African organizations. It combines operational modules (finance, CRM, HR, projects, procurement, documents, communications, workflows) with org-scoped AI assistants/agents that act on real records under permissions and approval controls.

## Product Surfaces
- **Web app (Next.js)**: `apps/web` — dashboard and module workspaces (finance, CRM, HR, projects, procurement, reports, meetings, communications, workflows, agents/command center, assistant, knowledge, settings/billing).
- **API (Django + DRF)**: `apps/api` — `/api/v1/*` JSON API, JWT auth, OpenAPI schema (`/api/schema/`, `/api/docs/`).
- **Background jobs (Celery)**: report generation/schedules and async tasks (inline fallback in some dev/test paths).

## Core Architecture Principles
- **Multi-tenant isolation**: business records are organization-scoped (`organization_id`); membership/role gates access.
- **Modular monolith**: Django apps per domain (`apps.finance`, `apps.crm`, `apps.hr`, `apps.procurement`, etc.) with application services, infrastructure models, and API interfaces.
- **Real records, no fabricated actions**: AI reads/writes real DB records; external/sensitive actions require explicit human approval where configured.
- **Auditability**: finance audit logs, AI activity/task records, approval records, report/content metadata.
- **Honest integrations**: unavailable providers/credentials return explicit unavailable/pending states (no simulated success).

## Module Map
| Domain | Capability |
|---|---|
| Accounts/Organizations | Auth (JWT), orgs, memberships, invites, roles, localization (country/base currency/timezone/FY start) |
| Finance | COA/journals, income/expenses, invoices/bills, approvals, budgets, reports/statements, manual FX rates, audit logs |
| CRM/Sales | Companies, contacts, leads, opportunities, pipeline metrics |
| HR | Employees, leave requests/approvals, payroll records |
| Projects/Operations | Projects/tasks, operations summary, activity records |
| Procurement | Purchase requests, approvals, POs, goods receipts, inventory/stock movements, RFQs/quotes/vendor links |
| Documents/Knowledge | Document records/storage metadata, knowledge base/chat context |
| Communications | Channels, DMs, read receipts, notifications, inbound email/SMS/webhook ingestion |
| Meetings | Meetings, agenda/minutes/action-item drafts, task creation from action items |
| Workflows/Automations | Workflow definitions/runs, templates, approval-gated email actions |
| AI | Assistant/Knowledge/Command Center chat, agent profiles/tasks/memory, model routing/fallback, voice STT/TTS |
| Reports/Analytics | Real-data reports, schedules, dashboard/analytics metrics |
| Billing | USD plans/trials, Winlib checkout/mobile-money flows, payment method + grace handling |
| Integrations | Provider connection records/callbacks (Google/Meta etc.), honest unavailable states |

## Request/AI Flow (high level)
1. User authenticates and selects an organization.
2. API resolves membership/role and applies org scoping.
3. Domain services perform validated DB mutations/read models.
4. AI endpoints (Assistant/Knowledge/Agents Command) resolve org context, enforce permissions, call OpenRouter through `infrastructure.ai.client` with model fallback/timeouts.
5. AI responses/actions are persisted as conversation/task/activity records; sensitive actions create approval-gated records.

## Deployment Topology
- Web: Vercel (`https://www.novixaai.site`).
- API: Vercel Django deployment (`https://novixa-api.vercel.app`).
- DB: PostgreSQL (Neon in production).
- AI: OpenRouter (chat + audio models configured by env).
- Payments: Winlib (USD billing flows).
