# Novixa API Documentation (Summary)

## Base
- Base URL (prod): `https://novixa-api.vercel.app/api/v1/`
- Auth: JWT Bearer (`Authorization: Bearer <access>`), obtained via `/auth/login/`.
- Schema: `/api/schema/` (OpenAPI), `/api/docs/` (Swagger UI), `/api/redoc/`.
- Org scoping: endpoints require/derive `organization_id` (query/body) and enforce membership/role.

## Main Route Groups
| Prefix | Purpose |
|---|---|
| `/health/` | health checks |
| `/auth/` | register/login/refresh/profile/password flows |
| `/organizations/` | orgs, members/invites, settings/localization |
| `/dashboard/`, `/notifications/` | dashboard and notifications |
| `/assistant/` | assistant chat, conversations/messages, voice transcribe/speak |
| `/knowledge/` | knowledge bases/docs/chat |
| `/agents/` | AI employees, tasks, command center execute/history |
| `/finance/` | accounts/journals/income/expenses/invoices/bills/vendors/budgets/approvals/reports/FX rates |
| `/crm/` | companies/contacts/leads/opportunities |
| `/hr/` | employees/leave/payroll |
| `/projects/` | projects/tasks |
| `/operations/` | operations summary |
| `/procurement/` | PRs, decisions, POs, receipts, inventory, RFQs/quotes/compare/award |
| `/documents/` | documents |
| `/reports/` | report CRUD/generate/templates/publish |
| `/meetings/` | meetings + notes generation/action-task creation |
| `/communications/` | channels/messages/DMs/read receipts/config/inbound webhook |
| `/workflows/`, `/automations/` | workflow defs/runs/templates and automations |
| `/marketing/`, `/analytics/` | marketing assets/campaigns/metrics, analytics |
| `/billing/` | plans/subscription/checkout/payment methods/cancel-reactivate |
| `/integrations/` | OAuth connections/callbacks/sync |
| `/exports/`, `/email/`, `/developer/` (`/webhooks/`, `/api-keys/`) | utilities/integrations |
| `/approvals/`, `/security/`, `/admin/` | unified approvals, security, platform admin |

## Notable Endpoints (recent)
- `POST /agents/command/` — command center (modes include ask/analyze/create); persists report for composite create and returns metadata.
- `POST /assistant/voice/transcribe/` / `POST /assistant/voice/speak/` — server-side STT/TTS (OpenRouter audio models).
- `POST /reports/generate/` and `POST /reports/{id}/publish/` — generate report; manager approval/publish gate.
- `POST /procurement/rfqs/` (+ `/quotes/`, `/quotes/{quote_id}/select/`, `/compare/`) — RFQ/quote comparison/award.
- `GET/POST /finance/exchange-rates/` — manual FX assumptions (owner/admin manage).
- `PATCH /communications/channels/{id}/config/` — configure provider/inbound secret (admin/owner).
- `POST /communications/channels/{id}/inbound/` — secret-protected inbound email/SMS/webhook ingestion (no auth; secret validated).

## Errors / Behavior
- Validation errors return 400 with message/details; permission errors 403; missing records 404.
- External-provider actions return honest unavailable/pending states when credentials/provider capabilities are missing.
- AI model calls use timeout/fallback; unavailable models fall through to configured fallbacks.
