# Novixa Security Specification

## Identity & Access
- JWT authentication for API access.
- Organization-scoped authorization: membership required; role-based permissions enforced.
- Roles include owner/admin/member/accountant/approver/viewer (legacy) plus domain-specific checks in services.
- Sensitive operations require elevated roles (e.g., approvals, report publish, FX rate management, channel ingestion config).

## Data Isolation
- Every business query/mutation scoped by `organization_id`.
- Cross-org access prevented by membership checks and org-filtered queries.

## Approval & Audit Controls
- Maker-checker for finance approvals; no self-approval.
- Workflow `send_email` actions require approval.
- Composite AI-generated reports are persisted as draft pending manager approval before publication.
- Finance audit logs record finance mutations/decisions.

## AI Safety
- AI uses real records and tool outputs; no fabricated completion claims.
- Agent permissions/tool allowlists limit capabilities.
- External content is treated as untrusted data.
- Reasoning/provider metadata stored only as needed for continuity; not exposed as secrets.

## Secrets / Configuration
- Secrets provided via environment variables (OpenRouter, Winlib, Meta/Google, Sentry, DB). No secrets committed.
- Inbound communications webhook protected by per-channel secret (constant-time compare).
- Public endpoints limited to explicitly intended webhooks/callbacks.

## Data Handling
- Soft deletion for selected financial records.
- Decimal for monetary values; UTC timestamps.
- File uploads/media served via configured storage; production should use durable object storage.

## Operational Controls
- CORS/CSRF/settings managed by Django/Vercel config.
- Rate limiting/throttling and monitoring can be enabled via platform/config (Sentry/infra).
