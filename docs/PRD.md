# Novixa AI — Product Requirements Document (PRD)

| Field                | Value                                                         |
| -------------------- | ------------------------------------------------------------- |
| **Product**          | Novixa AI — AI Business Operating System (AI-BOS)             |
| **Document version** | 1.0                                                           |
| **Status**           | Living document — reflects production system as of 2026-12-24 |
| **Owners**           | Product & Engineering                                         |
| **Production web**   | https://www.novixaai.site                                     |
| **Production API**   | https://novixa-api.vercel.app (`/api/v1/`)                    |
| **Related docs**     | `docs/INTEGRATIONS.md`, `docs/DEPLOYMENT.md`, `README.md`     |

---

## 1. Executive Summary

Novixa is a multi-tenant, AI-native Business Operating System that gives small and medium businesses one workspace to run **finance and accounting, sales/CRM, customer support, marketing and creative work, documents and knowledge, meetings and email, workflows, reporting, and a team of AI employees**. Every AI surface is grounded in the organisation's real records and acts through tools rather than fabricating results. Sensitive actions — payments, approvals, publishing, sending — are gated by human review, role-based access control, and an immutable audit trail.

The product is commercially packaged as a USD subscription SaaS (Solo, Business, Agency) with a **30-day free trial**, mobile-money and card payments through WinAggregator/Winlib, admin-issued coupons that can fully clear a subscription, and a platform-admin control tower for users, organisations, subscriptions, payments, AI usage, audit logs, settings, and coupons.

---

## 2. Product Vision & Principles

**Vision.** Every operator, no matter the size of the business, has a trustworthy AI back office that does the administrative work, cites real records, and escalates anything sensitive to a human.

**Design principles**

1. **Real records, real actions.** AI answers from live workspace data and calls deterministic tools. It never invents balances, contacts, bookings, payments, or completed tasks.
2. **Human control for sensitive work.** Maker–checker approvals, explicit permission gates, and confirmation for outward-facing or financial actions.
3. **Tenant isolation by default.** Every record, query, tool call, and file is scoped to the caller's organisation.
4. **Trustworthy accounting.** Double-entry books, integer-cent money, USD-only billing, UTC timestamps, immutability and reversal (not mutation) for posted entries.
5. **Observable and auditable.** Every significant action produces an audit entry; every subscription and usage decision is derivable from stored records.
6. **Calm, focused UX.** Grouped navigation, a NovaPulse-style dashboard, proactive guidance tied to real work, and responsive layouts for desktop and mobile.

---

## 3. Problem & Opportunity

SMEs run on disconnected tools and manual admin: spreadsheets for books, inboxes for sales and support, ad-hoc messages for approvals, and separate billing portals. Generic chatbots add risk because they hallucinate and cannot execute. Novixa closes the gap by combining:

- a **full operating stack** (finance, CRM, support, marketing, documents, knowledge, meetings, email, workflows, analytics),
- **role-based AI employees** and a natural-language **Command Center** that actually performs work, and
- **governance** (RBAC, approvals, audit logs, usage quotas) that makes AI safe to run a business on.

---

## 4. Goals, Non-Goals, and Success Metrics

### 4.1 Goals

| ID  | Goal                                                                                                                        |
| --- | --------------------------------------------------------------------------------------------------------------------------- |
| G1  | One workspace for daily business operations across finance, customers, knowledge, meetings, and automation.                 |
| G2  | AI grounded in live records that completes real actions through tools and escalates sensitive steps for approval.           |
| G3  | Predictable, transparent monetisation: 30-day trial, USD plans, live usage limits, coupons, mobile money and card checkout. |
| G4  | Enterprise-grade governance: tenant isolation, RBAC, maker–checker, audit logs, immutable postings.                         |
| G5  | Real-time feedback: notifications, live trial countdown, live usage and billing state, proactive assistance.                |
| G6  | Low-friction access: email/password, Google, GitHub, phone OTP, 2FA, staff invitations.                                     |

### 4.2 Non-Goals (current scope)

- Novixa does **not** pay the customer's clients or act as a payment processor for customer invoices. The Finance module records and tracks customer invoices/receivables, while Novixa subscription payments are collected via Winlib. Product marketing describes this capability as **Invoices & Receivables / Track receivables**, never "Get paid".
- Zoom/Teams meetings are not supported; Google Meet is the only video provider.
- Free-text AI is not used as the sole executor for financial writes; deterministic intents handle those actions.
- Legacy Starter/Pro/Business ($299) plans are retained for existing subscriptions but hidden from public pricing and new checkouts.

### 4.3 Success Metrics

| Area             | Metric                                                                                                                |
| ---------------- | --------------------------------------------------------------------------------------------------------------------- |
| Activation       | % of new signups completing onboarding, first AI conversation, and first record created within 24h                    |
| Trial conversion | Trial → paid conversion rate; trial-expiry reminders delivered; median days to first payment                          |
| Engagement       | Weekly active organisations; AI conversations per active org; tasks executed and approved                             |
| Trust            | % AI responses grounded in workspace records; approvals completed without bypass; audit coverage of sensitive actions |
| Monetisation     | MRR, ARPU by plan, coupon redemption rate, failed-payment recovery rate                                               |
| Reliability      | API availability ≥ 99.5%, p95 latency for dashboard endpoints, error rate < 1%                                        |
| Support          | Ticket first-response and resolution time; AI draft acceptance rate                                                   |

---

## 5. Personas & Roles

### 5.1 Customer personas

| Persona                           | Needs                                                                                  | Primary areas                                                                            |
| --------------------------------- | -------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| **Owner / Founder**               | Run the business end-to-end, control money and access, see real performance            | Dashboard, Command Center, Finance, Billing, Settings, Admin console (if platform staff) |
| **Finance Manager / Accountant**  | Accurate books, invoices, bills, approvals, statements, audits                         | Accounting, Budgets, Invoices, Vendors & Bills, Petty Cash, Reconciliation, Approvals    |
| **Sales / Account Manager**       | Pipeline, contacts, activities, follow-ups                                             | CRM, Assistant, Meetings, Email                                                          |
| **Support Agent**                 | Triage tickets, draft replies, channels                                                | Support, Knowledge                                                                       |
| **Marketer / Creative**           | Campaigns, social posts, flyers, AI imagery                                            | Marketing, Creative Studio                                                               |
| **Operator / Staff Member**       | Day-to-day tasks, AI employees, workflows                                              | Command Center, AI Employees, Workflows, Documents, Reports                              |
| **Platform Admin (Novixa staff)** | Operate the SaaS: users, orgs, billing, payments, AI usage, coupons, platform settings | Admin Console                                                                            |

### 5.2 Role model (within an organisation)

Every membership has one role:

| Role       | Capabilities                                                                                                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Owner**  | Full access including `organization.delete`, billing management, staff management, security, developer, all finance and approvals. Last owner protected from removal/demotion. |
| **Admin**  | Manage organisation settings, members, billing, security, developer, workflows, approvals. Cannot delete the organisation.                                                     |
| **Member** | Read/write operational data per permission matrix; cannot manage members, billing, security, developer, or delete protected records.                                           |
| **Accountant** | Read all workspace data; record and update finance/accounting data (income, expenses, invoices, bills, budgets, journals, reconciliations). Finance writes still follow maker–checker; cannot decide approvals. |
| **Approver** | Read all workspace data and decide maker–checker approval requests (income, expense, budget, bill, petty cash voucher) in the approvals queue. Cannot post finance records or manage members/billing. |
| **Viewer** | Read-only workspace access across modules; cannot mutate operational, finance, or administrative data. |

Platform superusers (`is_staff` / `is_superuser`) additionally access `/admin` (Admin Console) and `/api/v1/admin/*` via `AdminGate` and `IsAdminUser`.

### 5.3 Permission matrix (authoritative module)

Permissions are defined in `apps/api/apps/organizations/domain/permissions.py`. Representative rules:

| Permission                                                                 | Owner | Admin | Member | Accountant | Approver | Viewer |
| -------------------------------------------------------------------------- | ----- | ----- | ------ | ---------- | -------- | ------ |
| `organization.read`, `members.read`, `billing.read`                        | ✓     | ✓     | ✓      | ✓          | ✓        | ✓      |
| `organization.update`, `members.create/delete`, `billing.manage`           | ✓     | ✓     | —      | —          | —        | —      |
| `organization.delete`                                                      | ✓     | —     | —      | —          | —        | —      |
| `security.read`, `developer.manage`                                        | ✓     | ✓     | —      | —          | —        | —      |
| `workflows.create/update/delete`, `automations.create`                     | ✓     | ✓     | —      | —          | —        | —      |
| `automations.run`, `assistant.use`, `agents.use`, `dashboard.read`         | ✓     | ✓     | ✓      | ✓          | ✓        | ✓      |
| `crm.create/read/update`                                                   | ✓     | ✓     | ✓      | —          | —        | —      |
| `crm.delete`, `knowledge.delete`, `documents.delete`                       | ✓     | ✓     | —      | —          | —        | —      |
| `finance.read`                                                             | ✓     | ✓     | ✓      | ✓          | ✓        | ✓      |
| `finance.write` (double-entry record lifecycle)                            | ✓     | ✓     | ✓      | ✓          | —        | —      |
| `finance.approve` (maker–checker decisions)                                | ✓     | ✓     | —      | —          | ✓        | —      |
| `finance.settings`                                                         | ✓     | ✓     | —      | —          | —        | —      |

General write permission for non-finance modules is limited to Owner/Admin/Member;
Accountant and Approver are scoped to finance endpoints and Viewer is read-only.
Finance writes by any role still pass maker–checker when enabled.

Staff are added by Owner/Admin from **Settings → Team & access** using a real email; the platform creates a single-use invite link (7-day expiry, hashed token, email-bound) and assigns a role (admin, member, accountant, approver, or viewer). Owners/Admins can update roles and remove members; the last owner cannot be demoted or removed.

---

## 6. Scope & Release Status

### 6.1 Live / implemented

- Authentication: email/password, JWT sessions, Google Sign-In, phone OTP via Winlib SMS, 2FA (TOTP), password reset/change, avatar, session listing/revocation.
- Organisations, memberships, staff onboarding, RBAC, organisation switcher, onboarding.
- Dashboard, proactive insights, notifications (in-app, native device notifications, realtime polling).
- AI Assistant (streaming chat, uploads, model rotation/failover), AI Employees (catalog, tasks, approvals, goals, performance, runs, per-agent memory and permission/tool scopes), Command Center.
- Unified Approvals Center aggregating finance approval requests, HR leave requests, procurement purchase requests, and AI agent tasks into one queue with source/status filtering, summary counts, and role-checked decisions (owner/admin/approver, maker–checker blocks self-approval).
- Business Operations module: departments, assets, software licenses, contracts, and business objectives with summary metrics, org isolation, RBAC, and audit logs.
- Finance & accounting: accounts, periods, journals, income, expenses, budgets, invoices/AR, vendors/bills/AP, petty cash, bank accounts/reconciliation, tax rates, approvals, audit log, trial balance, income statement, balance sheet, cash flow, AI snapshot, finance AI tools.
- CRM: companies, contacts, leads and conversion, opportunities, pipeline, notes, activities, calls, feedback, client insights, recommendations.
- Support: channels, tickets, messages, AI replies, assignment, canned responses, stats.
- Marketing: assets, generation, campaigns, social connections/posts, Facebook ads (caption generation/scheduling, optional Meta ad ID linking, live Meta Graph insights refresh or explicit unavailable state), setup requests.
- Additional department workspaces: HR (employees, leave requests), Projects & Tasks, Procurement & Inventory (vendors, purchase requests, inventory), Compliance & Risk, Integrations Marketplace.
- Creative Studio: template-based flyer/postcard/brochure/square PNG rendering and AI image generation (OpenRouter).
- Documents, Knowledge (upload, chunks, RAG chat), Reports, Exports (PDF, DOCX, PPTX).
- Meetings (Google Meet only), Google Calendar connect/events/reminders, booking links and public booking page.
- Gmail integration: connect/status, inbox list/search, message read, AI draft, send, reply.
- Workflows: visual builder node registry, validation, publish, run, run history; real graph execution from trigger nodes with condition branching (true/false handles), retries, `on_error=continue`, AI generation, in-app notifications, task creation, CRM contact/company create or update, and approval-gated email (sent only after a human approves the queued finance `ApprovalRequest`); HTTP requests are restricted to public http(s) URLs (private/loopback/reserved IPs blocked). Automations runs.
- Analytics (overview, revenue, MRR, ARR, retention, churn, AI usage, performance, satisfaction; 15s polling on overview): real database values only; missing data returns explicit `available: false`, `null`, or empty series with a reason instead of zeros/fabricated baselines, and revenue/AI series are real 12-month calendar-month buckets from paid invoices and `AiUsageRecord`.
- Security (audit logs, backups record, security status), Developer (API keys, webhooks).
- Billing: plans/catalog, 30-day no-card trial, subscriptions, coupons (admin create/toggle, user redeem), usage limits, Winlib mobile money/card payments, manual payment requests, invoices/documents, refunds, webhooks (Winlib + Dodo).
- Admin console: overview, users, organisations, subscriptions, payments, invoices, manual payments, analytics, AI usage, audit logs, coupons, settings.
- Public site: landing with interactive autoplay demo, pricing, about, privacy, terms, refund policy, public booking.

### 6.2 Pending external dependencies

| Item                                            | Status                                                                                                                     | Unblock action                                                                                                                                                              |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Google Calendar + Gmail live consent            | Works in Google **Testing** mode with added test users; app not yet published/verified                                     | Publish OAuth consent screen / add test users; Calendar verification 1–4 weeks; Gmail restricted scopes add CASA (weeks–months)                                              |
| OpenRouter AI image generation                  | Client + endpoint implemented; returns 402                                                                                 | Add OpenRouter credits                                                                                                                                                      |
| Meta (Facebook/Instagram/WhatsApp) live posting | OAuth/discovery/posting and ad insights code implemented; pending `META_APP_ID`/`META_APP_SECRET` in Vercel production and Meta review | Set Meta app credentials, add redirect URI `https://www.novixaai.site/marketing/callback`, pass App Review/Advanced Access, switch app to Live, complete Business Verification |
| Sentry observability                            | DSN/org/project/auth token not configured                                                                                  | Create Sentry project and set `SENTRY_DSN` plus source-map upload secrets if desired                                                                                        |
| Winlib recurring/stored-method renewals         | Renewal job implemented with 7-day grace; Winlib stored-method auto-charge capability unconfirmed                           | Confirm Winlib recurring charge API/saved payment-method support; otherwise subscriptions move to `past_due` and require manual payment                                       |
| Vercel Git auto-deploy                          | Manual `vercel --prod` is used                                                                                             | Connect repo/deploy hooks in dashboards                                                                                                                                     |
| Render legacy service/DB cleanup                | Pending dashboard access                                                                                                   | Remove legacy resources                                                                                                                                                     |

---

## 7. System Architecture

### 7.1 High-level topology

```
Browser (desktop / mobile)
   │  HTTPS, JWT access/refresh
   ▼
Next.js 15 web app  ──(/api/v1/* server proxy)──►  Django 5 + DRF API (Vercel serverless)
   │                                                    │
   │                                                    ├── Neon PostgreSQL 16 (+pgvector)
   │                                                    ├── Redis (cache / Celery broker)
   │                                                    └── External services
   │                                                          ├── OpenRouter (LLM + images)
   │                                                          ├── Winlib / WinAggregator (payments + SMS)
   │                                                          ├── Google OAuth / Calendar / Gmail
   │                                                          ├── SMTP (transactional email)
   │                                                          └── Meta Graph (optional)
```

- **Web**: Next.js 15 App Router, React 19, TypeScript, Tailwind, shadcn/ui, TanStack Query, Zustand, Framer Motion. Browsers call the web origin; Next.js route handlers proxy `/api/v1/*` to the API.
- **API**: Python 3.12, Django 5.1, DRF, SimpleJWT, Celery + django-celery-beat, drf-spectacular (OpenAPI at `/api/schema/`, Swagger at `/api/docs/`).
- **Hosting**: Vercel (web + API), Neon Postgres.

### 7.2 Backend code organisation (Clean Architecture)

Each domain app under `apps/api/apps/<domain>/` follows:

```
domain/          entities, value objects, enums, repository ports, exceptions
application/     use-case services, DTOs, policy/approval logic
infrastructure/  ORM models, repository implementations, dependencies, clients
interfaces/      DRF views, serializers, URL routes
```

Shared infrastructure lives in `apps/api/infrastructure/` (AI client/quota/images, external Winlib, Celery tasks, persistence helpers). Settings are split under `config/settings/` (`base`, `development`, `test`, `production`).

### 7.3 Backend domains

`accounts`, `organizations`, `workflows`, `automations`, `ai_engine`, `assistant`, `knowledge`, `crm`, `finance`, `support`, `marketing`, `documents`, `creatives/exports`, `reports`, `meetings`, `email`, `agents`, `billing`, `platform_admin`, `dashboard`, `analytics`, `security`, `developer`, `support`, `core`.

### 7.4 Frontend structure

- `src/app/`: App Router routes (public marketing, auth, dashboard route group, callbacks).
- `src/features/*`: feature modules (api, hooks, components, types): admin, agents, analytics, approvals, assistant, auth, automations, billing, compliance, creative, crm, dashboard, developer, documents, email, exports, finance, guides, hr, integrations, knowledge, marketing, meetings, operations, organizations, procurement, projects, reports, security, settings, support, workflow-builder, workflows.
- `src/components/`: UI primitives (shadcn), layout (grouped sidebar, topbar, mobile nav, footer), providers, shared.
- `src/lib/`: API client/endpoints/errors, constants (routes, nav groups), formatters, validations.

### 7.5 Navigation map (sidebar groups)

| Group                     | Items                                                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Command                   | Dashboard, Command Center, Approvals, AI Workforce, Goals                                                                |
| Finance                   | Finance Overview, Accounting, Budgets, Invoices, Vendors & Bills, Petty Cash, Reconciliation                             |
| Business Operations       | Business Operations, Projects & Tasks, Procurement & Inventory, Human Resources, CRM, Support, Compliance & Risk          |
| Automation & AI           | Workflows, Automations, Integrations, Assistant, Agent Library                                                            |
| Communications & Growth   | Marketing, Email, Meetings, Creative Studio                                                                              |
| Knowledge                 | Knowledge Base, Documents, Reports, Analytics                                                                             |
| Workspace & Admin         | Billing, Security, Developer, Settings                                                                                    |
| Staff only                | Admin Console                                                                                                             |

---

## 8. Core Domain Model & Invariants

### 8.1 Shared model conventions

- UUID primary keys, `created_at` / `updated_at` timestamps, all stored in UTC (`TIME_ZONE="UTC"`, `USE_TZ=True`).
- Soft deletion where supported via base model flags; deletes that affect financial integrity are prohibited or reversed instead of removed.
- Money stored as integer cents; display/formatting in USD unless a domain entity specifies a currency. Billing is USD-only.
- Organisation-scoped uniqueness and indexes; every service call verifies membership and permission.

### 8.2 High-level entity catalogue

| Domain                | Key entities                                                                                                                                                                                                                                                                                                                |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Accounts              | `User`, `SocialAccount`, `EmailVerificationToken`, `PasswordResetToken`, `UserSession`, `PhoneOtp`                                                                                                                                                                                                                          |
| Organisations         | `Organization` (plan, business context, onboarding, logo), `Membership` (role), invitations                                                                                                                                                                                                                                 |
| Billing               | `Plan`, `Subscription`, `Invoice`, `Coupon`, `PaymentEvent`, `UsageRecord`, `PaymentRequest`, `PaymentIntent`                                                                                                                                                                                                               |
| Finance               | `FinancialPeriod`, `Account`, `JournalEntry`, `JournalLine`, `Income`, `Expense`, `Budget`, `BudgetLine`, `Invoice`, `InvoiceItem`, `Payment`, `Vendor`, `Bill`, `BillPayment`, `PettyCashAccount`, `PettyCashVoucher`, `BankAccount`, `Reconciliation`, `BankTransaction`, `TaxRate`, `ApprovalRequest`, `FinanceAuditLog` |
| CRM                   | `Company`, `Contact`, `Lead`, `Opportunity`, `CrmNote`, `CrmActivity`, `ClientFeedback`                                                                                                                                                                                                                                     |
| Agents                | `Agent`, `AgentTask`, `Goal`, `AgentRun`, `AgentMemory`                                                                                                                                                                                                                                                                     |
| Assistant / Knowledge | `Conversation`, `Message`, `KnowledgeDocument`, `KnowledgeChunk` (pgvector), `KnowledgeConversation`, `KnowledgeMessage`, `Document` (AI engine)                                                                                                                                                                            |
| Documents / Reports   | `StudioDocument`, `DocumentJob`, `Report`, `ReportSchedule`                                                                                                                                                                                                                                                                 |
| Marketing             | `MarketingAsset`, `Campaign`, `SocialConnection`, `FacebookAdCampaign`, `SocialPost`, `SetupRequest`                                                                                                                                                                                                                        |
| Meetings / Email      | `CalendarConnection`, `Meeting`, `BookingLink`, `Booking`, `MeetingReminder`, `GmailConnection`                                                                                                                                                                                                                             |
| Support               | `SupportChannel`, `Ticket`, `TicketMessage`, `CannedResponse`                                                                                                                                                                                                                                                               |
| Business Operations   | `Department`, `Asset`, `SoftwareLicense`, `Contract`, `BusinessObjective`                                                                                                                                                                                                                                                   |
| HR / Projects / Procurement / Compliance | `Employee`, `LeaveRequest`, `Project`, `ProjectTask`, `PurchaseRequest`, `InventoryItem`, `StockMovement`, `ComplianceRecord` (per department app)                                                                                                                                       |
| Integrations          | `IntegrationConnection`, `IntegrationEvent`                                                                                                                                                                                                                                                                                 |
| Workflows             | `Workflow`, `AutomationRun`                                                                                                                                                                                                                                                                                                 |
| Platform / Ops        | `Notification`, `AiUsageRecord`, `AuditLog`, `BackupRecord`, `PlatformSetting`, `WebhookEndpoint`, `WebhookDelivery`, `ApiKey`, `PublicEvent`                                                                                                                                                                               |

---

## 9. Functional Requirements

Requirement IDs are stable references for design, QA, and traceability. Priority: **P0** launch-critical, **P1** important, **P2** enhancement.

### 9.1 Authentication, Identity & Onboarding

| ID      | Requirement                                                                                                                                                                                                                                                                                    | Priority |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| AUTH-01 | Users register and sign in with email + password; passwords validated and hashed by Django auth; JWT access/refresh tokens issued.                                                                                                                                                             | P0       |
| AUTH-02 | Email verification and password reset flows exist; verification state shown and enforced where configured.                                                                                                                                                                                     | P1       |
| AUTH-03 | Google Sign-In via OAuth 2.0 with PKCE; API exchanges code and verifies Google ID token server-side at `POST /auth/social/google/`; canonical origin handling and clear callback error mapping.                                                                                                | P0       |
| AUTH-04 | GitHub OAuth sign-in supported as an alternative when configured.                                                                                                                                                                                                                              | P2       |
| AUTH-05 | Phone OTP sign-in: `POST /auth/phone/request-otp/` sends a 6-digit code via Winlib SMS; `POST /auth/phone/verify-otp/` verifies it. Codes are hashed, single-use, expiring, attempt-limited, and rate-limited. A first-time verified number auto-creates an account plus default organisation. | P0       |
| AUTH-06 | Invalid/expired OTP returns `401 invalid_otp` without leaking whether the account exists.                                                                                                                                                                                                      | P0       |
| AUTH-07 | Two-factor authentication (TOTP): setup, confirm, disable, and login verification (`/auth/2fa/*`).                                                                                                                                                                                             | P1       |
| AUTH-08 | Session management: list sessions (`GET /auth/sessions/`) and revoke a session (`DELETE /auth/sessions/<id>/`).                                                                                                                                                                                | P1       |
| AUTH-09 | Users can change password, update profile and upload avatar.                                                                                                                                                                                                                                   | P1       |
| AUTH-10 | Every new signup (register, phone OTP, Google) triggers a real-time admin SMS notification to `ADMIN_NOTIFICATION_PHONE` containing Name, Organisation, Subscription, and Date; sent post-commit, clipped to 160 chars, failure-isolated from the signup transaction.                          | P0       |
| AUTH-11 | On first login, users complete onboarding (organisation details, business context) before reaching value; onboarding state is persisted.                                                                                                                                                       | P0       |
| AUTH-12 | Auth screens and callbacks work on mobile and desktop with clear error messages for misconfigured providers, denied consent, and expired state.                                                                                                                                                | P0       |

**Acceptance criteria (samples).**

- Given a valid phone number, requesting OTP yields a provider-accepted SMS and creates a hashed OTP record valid for its TTL; wrong code increments attempts and returns 401.
- Given a new Google signup, an admin SMS is sent once after commit and a default subscription/trial is created.
- Publish callback errors shown to users map to readable messages (e.g., access denied, missing configuration).

### 9.2 Organisations, Workspaces, Staff & RBAC

| ID     | Requirement                                                                                                                                                               | Priority |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| ORG-01 | Users can belong to one or more organisations; all business data is scoped by `organization_id`. Every API query joins membership and returns 403 for non-members.        | P0       |
| ORG-02 | Organisation creation, bootstrap, detail/update, logo upload, and org switching are supported.                                                                            | P0       |
| ORG-03 | Roles: Owner, Admin, Member. Permissions enforced server-side per the matrix in §5.3.                                                                                     | P0       |
| ORG-04 | Owners/Admins can add staff by email from **Settings → Team & access**; missing accounts are created with a one-time temporary password; role assigned.                   | P0       |
| ORG-05 | Owners/Admins can change a member's role and remove a member; the last owner cannot be demoted or removed.                                                                | P0       |
| ORG-06 | Staff can log in and use features appropriate to their role; UI hides/guards admin-only settings sections. Staff trying an admin-only action (e.g., billing) receive 403. | P0       |
| ORG-07 | Invitations (create/list/delete) supported for organisations, with expiry and acceptance flow.                                                                            | P1       |
| ORG-08 | Seat limits per plan are enforced on member addition.                                                                                                                     | P1       |

### 9.3 Dashboard, Proactive Assistance & Notifications

| ID      | Requirement                                                                                                                                                                                                                                                                                         | Priority |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| DASH-01 | NovaPulse-style dashboard shows real overview metrics, activity, and usage for the active organisation; metrics derive from stored records.                                                                                                                                                         | P0       |
| DASH-02 | Actionable insights endpoint `GET /dashboard/insights/` returns real, linkable suggestions based on pending work, profile completeness, knowledge, finance, and goals.                                                                                                                              | P0       |
| DASH-03 | Proactive assistant popup appears every 15s globally, and after 10s when the user is on a relevant sidebar section; each item has an actionable link and can be dismissed. It must not block clicks.                                                                                                | P0       |
| DASH-04 | Notifications list, mark-one-read, mark-all-read; notification items may carry title, body, type, and link.                                                                                                                                                                                         | P0       |
| DASH-05 | Notifications are polled every 15s while the tab is foregrounded; the bell shows unread count and a dropdown list.                                                                                                                                                                                  | P0       |
| DASH-06 | Users can enable browser/device notifications. New unread alerts trigger a native OS notification (desktop and Android; iOS falls back to in-app) plus an in-app toast. Permission is requested once per device without blocking and can be enabled from the bell menu; blocked state is explained. | P0       |
| DASH-07 | Device notifications are deduplicated per notification ID via local storage so refreshes do not re-alert.                                                                                                                                                                                           | P1       |
| DASH-08 | Usage and subscription information refresh live (15s polling) across dashboard and billing.                                                                                                                                                                                                         | P0       |

### 9.4 AI Assistant & AI Engine

| ID    | Requirement                                                                                                                                                                                                                                          | Priority |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| AI-01 | Streaming chat assistant with conversation list, message history, uploads, and model info endpoint.                                                                                                                                                  | P0       |
| AI-02 | OpenRouter is the sole AI provider. Primary and fallback model lists are settings-driven (`AI_DEFAULT_MODEL`, `AI_FALLBACK_MODELS`); requests rotate across models per request and fail over on errors, empty visible text, or tool-only mismatch.   | P0       |
| AI-03 | Configured timeouts (`AI_REQUEST_TIMEOUT`, `AI_TOTAL_TIMEOUT_SECONDS`, no SDK retries) prevent hanging requests/502s.                                                                                                                                | P0       |
| AI-04 | AI responses use real workspace records/tools. The assistant must not fabricate completed actions, payments, or records; if an action cannot be performed it says so and offers the next step.                                                       | P0       |
| AI-05 | Token usage is metered per organisation against monthly plan allowance and daily cap; usage records are persisted. When limits are reached, the assistant surfaces a `[usage-limit]` marker that opens the usage dialog with upgrade/limit guidance. | P0       |
| AI-06 | Owners can lower the organisation's daily AI token cap from Settings → AI usage; limits are shown with used/remaining values and refresh live.                                                                                                       | P1       |
| AI-07 | AI image generation via OpenRouter Images API using `AI_IMAGE_MODEL` (default `tencent/hy-image-v3.5-preview`), supporting aspect ratios/resolutions; provider errors (401/402/403/404/429) produce actionable messages (e.g., add credits).         | P1       |
| AI-08 | Knowledge RAG: upload documents (size-capped with clear client error instead of bare 413), chunk, embed (pgvector), retrieve and cite in answers; knowledge chat conversations.                                                                      | P0       |
| AI-09 | AI is available in context-specific surfaces: CRM follow-ups/insights, Support ticket replies, Marketing copy, Document Q&A, Reports narrative, Finance snapshot/tools, Gmail draft.                                                                 | P1       |

### 9.5 AI Employees, Tasks, Goals & Command Center

| ID     | Requirement                                                                                                                                                                                                                                                                                    | Priority |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| EMP-01 | Preconfigured AI employee catalog (34 roles across Finance, HR, Operations, Sales, Marketing, Customer Support, Projects, Administration, Executive) with ability to hire/seed, list, update, and remove.                                                                                      | P0       |
| EMP-02 | Each AI employee has a role/department, type, description, and scoped system prompt; organisation-scoped.                                                                                                                                                                                      | P0       |
| EMP-03 | Tasks can be created, listed, updated, executed by an AI employee, and reviewed. Task execution produces evidence and does not silently perform sensitive actions.                                                                                                                             | P0       |
| EMP-04 | Tasks requiring human sign-off can be approved/rejected; approval decisions are audited.                                                                                                                                                                                                       | P0       |
| EMP-05 | Goals can be created, tracked, updated, and viewed with progress.                                                                                                                                                                                                                              | P1       |
| EMP-06 | Performance view reports completion rates, task throughput, and agent activity.                                                                                                                                                                                                                | P1       |
| EMP-07 | Agent library: per-type agents (sales, marketing, HR, finance, legal, research, support, executive), run history, and direct runs.                                                                                                                                                             | P1       |
| CMD-01 | Command Center accepts a natural-language request, routes to the relevant department/agent, and returns a grounded answer.                                                                                                                                                                     | P0       |
| CMD-02 | Deterministic real actions: add CRM client/contact, add CRM company, record income, draft expense (goes through approval where required), create petty cash voucher, create budget, create customer invoice, and answer finance questions (receivables, payables, budgets, financial summary). | P0       |
| CMD-03 | Missing required fields prompt a clarifying question (`needs_information`) rather than creating partial records.                                                                                                                                                                               | P0       |
| CMD-04 | Command responses report intent, status (`completed`, `pending_approval`, `needs_information`, `ok`, `unrecognized`), answer text, and record IDs where applicable.                                                                                                                            | P0       |
| CMD-05 | Sensitive/complex requests (e.g., payments, publishing, sending) are not executed silently; they escalate for approval or explain required manual steps.                                                                                                                                       | P0       |

### 9.6 Finance & Accounting

| ID     | Requirement                                                                                                                                                                                                | Priority |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| FIN-01 | Double-entry ledger: chart of accounts, journal entries and lines; every posting balances debits and credits; posted journals are immutable and corrected via reversal entries.                            | P0       |
| FIN-02 | Financial periods can be created and closed; closed periods reject new postings.                                                                                                                           | P0       |
| FIN-03 | Income and expense records with categories, amounts (integer cents), dates, and reference links; creating an expense can generate the appropriate journal and approval.                                    | P0       |
| FIN-04 | Budgets with budget lines; variance/utilisation reporting.                                                                                                                                                 | P1       |
| FIN-05 | Customer invoices (AR): line items, tax, numbering, status lifecycle, sending, and payment recording; overdue tracking.                                                                                    | P0       |
| FIN-06 | Vendors and vendor bills (AP): bill entry, approval, payment scheduling/recording, outstanding payables.                                                                                                   | P0       |
| FIN-07 | Petty cash accounts, vouchers, disbursement, and replenishment.                                                                                                                                            | P1       |
| FIN-08 | Bank accounts, bank transactions, reconciliation sessions, transaction matching and completion; reconciliation suggestions.                                                                                | P1       |
| FIN-09 | Tax rates configuration and application to invoices/bills.                                                                                                                                                 | P1       |
| FIN-10 | Maker–checker: when enabled in organisation finance settings, an approval request cannot be approved by its requester; approve/reject decisions apply to the underlying record atomically and are audited. | P0       |
| FIN-11 | Finance audit log for sensitive operations (immutable, organisation-scoped) plus a general finance approvals inbox.                                                                                        | P0       |
| FIN-12 | Financial statements: trial balance, income statement, balance sheet, cash flow.                                                                                                                           | P0       |
| FIN-13 | Finance AI snapshot and finance AI tools provide grounded summaries and deterministic creation intents.                                                                                                    | P0       |
| FIN-14 | All amounts displayed with consistent USD/decimal formatting; no floating-point drift in storage or aggregation.                                                                                           | P0       |
| FIN-15 | Finance overview exposes real KPIs (income, expenses, profit, cash, receivables, payables, pending approvals).                                                                                             | P0       |

### 9.7 CRM

| ID     | Requirement                                                                                                           | Priority |
| ------ | --------------------------------------------------------------------------------------------------------------------- | -------- |
| CRM-01 | Manage companies and contacts; the Clients tab exposes **Add client** in the UI; create/edit/delete with role checks. | P0       |
| CRM-02 | Leads capture and conversion to contact/company/opportunity.                                                          | P1       |
| CRM-03 | Opportunities and stage-based pipeline view.                                                                          | P1       |
| CRM-04 | Notes and activities attached to records; calls log with outcomes; AI follow-up generation on activities.             | P1       |
| CRM-05 | Client feedback capture and listing.                                                                                  | P2       |
| CRM-06 | Client insights and recommendations endpoints produce grounded next-step suggestions.                                 | P1       |
| CRM-07 | All CRM records are organisation-scoped and searchable/filterable.                                                    | P0       |

### 9.8 Support

| ID     | Requirement                                                                            | Priority |
| ------ | -------------------------------------------------------------------------------------- | -------- |
| SUP-01 | Support channels (email/chat/etc.) CRUD.                                               | P1       |
| SUP-02 | Tickets with status, priority, requester, assignment, and threaded messages.           | P0       |
| SUP-03 | AI reply drafting for a ticket, grounded in ticket context and knowledge; human sends. | P1       |
| SUP-04 | Canned responses and support statistics (open, resolved, response metrics).            | P2       |
| SUP-05 | Ticket assign and status lifecycle transitions.                                        | P1       |

### 9.9 Marketing & Creative Studio

| ID     | Requirement                                                                                                                                      | Priority |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------- |
| MKT-01 | Marketing assets library with CRUD.                                                                                                              | P1       |
| MKT-02 | AI generation for campaign copy/assets; campaigns with scheduling/status; setup requests.                                                        | P1       |
| MKT-03 | Social connections and social posts; Instagram two-step media publish; publishing never reports fake success — failures surface truthful errors. | P1       |
| MKT-04 | Facebook ads records with AI caption generation and scheduling; link an optional Meta Ads Manager ad ID via `PATCH /marketing/facebook/ads/<id>/`; refresh calls Meta Graph insights with the connected Facebook token and `ads_read` scope, or returns `available: false` with a reason and leaves metrics unchanged (no fabricated/zeroed data). | P2       |
| MKT-05 | Live Meta publishing requires configured Graph token/OAuth app, per-org Facebook Page, Instagram Business account, and WhatsApp Business number; failures are reported per channel. | P2       |
| CRE-01 | Creative Studio renders template assets to PNG: flyer, postcard, brochure, square, with title/subtitle/body/contact/brand/accent.                | P0       |
| CRE-02 | Creative Studio AI image tab calls `/exports/ai-image/` and displays results/errors.                                                             | P1       |
| CRE-03 | Export endpoints validate membership and input schema; return downloadable binary content with sensible filenames and MIME types.                | P0       |

### 9.10 Documents, Knowledge, Reports & Exports

| ID      | Requirement                                                                                                                                                      | Priority |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| DOC-01  | Studio documents: create, list, update, delete; document jobs for async processing with status polling.                                                          | P1       |
| DOC-02  | AI engine document ingestion and semantic search (pgvector).                                                                                                     | P1       |
| KNOW-01 | Knowledge documents upload/list/detail/delete with chunking and embeddings; uploads over 4 MB rejected client-side with a clear message; server enforces limits. | P0       |
| KNOW-02 | Knowledge conversations and RAG messages with citations/grounding.                                                                                               | P0       |
| REP-01  | Reports list, templates, generate, detail; report types and date ranges; generated reports persist.                                                              | P1       |
| REP-02  | Report scheduling model supported.                                                                                                                               | P2       |
| EXP-01  | Generic file export `POST /exports/file/`: PDF, DOCX, PPTX from title/content and optional slides.                                                               | P0       |
| EXP-02  | Template image export `POST /exports/image/`: PNG asset rendering.                                                                                               | P0       |
| EXP-03  | AI image export `POST /exports/ai-image/`: OpenRouter image generation with aspect ratio/resolution.                                                             | P1       |
| EXP-04  | Exports are wired into Assistant header, Reports, and Meeting presentation decks.                                                                                | P0       |

### 9.11 Meetings, Calendar, Google Meet & Gmail

| ID     | Requirement                                                                                                                                                                                                                                  | Priority |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| MTG-01 | Meetings CRUD with title, attendees, time (UTC), agenda, reminders, status.                                                                                                                                                                  | P0       |
| MTG-02 | Google Meet is the only video provider. Zoom/Teams options are removed from the UI.                                                                                                                                                          | P0       |
| MTG-03 | Connecting Google Calendar uses OAuth (`GOOGLE_CALENDAR_CLIENT_ID/SECRET`, falling back to sign-in client), shared redirect `https://www.novixaai.site/calendar/callback`, and a service suffix in state to distinguish Calendar from Gmail. | P0       |
| MTG-04 | Creating a meeting link creates a real Google Calendar event with a Google Meet conference link and reminders; if Calendar is not connected, an explicit actionable error is shown.                                                          | P0       |
| MTG-05 | Calendar events can be listed/created from Novixa; meeting reminders CRUD; meeting cards expose a calendar-add dialog.                                                                                                                       | P1       |
| MTG-06 | Meeting presentation PowerPoint: a dialog collects details then generates a real PPTX.                                                                                                                                                       | P1       |
| MTG-07 | Booking links with public booking page `/book/[slug]`; public booking endpoint creates bookings without authentication.                                                                                                                      | P1       |
| GML-01 | Gmail OAuth connect/status; inbox listing with search and message detail.                                                                                                                                                                    | P0       |
| GML-02 | AI draft generation grounded in the email thread; user reviews/edits before sending.                                                                                                                                                         | P0       |
| GML-03 | Send and reply through Gmail API; errors are surfaced truthfully.                                                                                                                                                                            | P0       |
| GML-04 | Google connection failures (403 access_denied in Testing mode, unverified app warning) are explained with remediation.                                                                                                                       | P0       |

### 9.12 Workflows & Automations

| ID    | Requirement                                                                                                                                                                                    | Priority |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| WF-01 | Workflow CRUD with draft/published states, validation, and run history.                                                                                                                        | P1       |
| WF-02 | Visual builder supports node types: triggers (`manual`, `schedule`, `webhook`, `record_created`), conditions (`if_else`, `filter` with True/False handles and field/operator/value config), actions (`ai_generate`, `notify`, `create_task`, `crm`, approval-gated `send_email`, `http_request`). The node inspector edits label/description/config (text, textarea, number, select, JSON). | P1       |
| WF-03 | Publishing validates graph structure; runs traverse the real graph from trigger/no-incoming nodes, follow true/false branches, retry failed nodes (capped), support `on_error=continue`, record status/outputs, and mark runs FAILED when processing fails. `send_email` queues a finance `ApprovalRequest` (`entity_type=workflow_email`) and sends via email only after human approval; HTTP nodes block non-http(s) and private/loopback/reserved targets. | P1       |
| WF-04 | Automation runs list/detail and trigger endpoint; runs remain auditable.                                                                                                                       | P1       |
| WF-05 | Workflow and automation write actions require Owner/Admin; members can run where permitted.                                                                                                    | P1       |

### 9.13 Analytics, Security & Developer

| ID     | Requirement                                                                         | Priority |
| ------ | ----------------------------------------------------------------------------------- | -------- |
| ANL-01 | Analytics overview refreshes every 15s and on window focus, using real records only. Missing metrics return `available: false`, `null`, or an empty series with a reason; the UI shows explicit empty/unavailable states rather than fabricated values (demo values appear only under explicit demo mode). | P0       |
| ANL-02 | Paid invoice revenue (12 calendar-month series), MRR, ARR, retention, churn, AI usage (`AiUsageRecord`), automation success, CSAT (rated client feedback), and performance views. Latency is reported unavailable when not instrumented. | P1       |
| ANL-03 | Public analytics event capture endpoint for anonymous marketing events.             | P2       |
| SEC-01 | Audit log listing (organisation-scoped) for significant actions; append-only.       | P0       |
| SEC-02 | Security status endpoint summarising posture; backup records/trigger endpoint.      | P1       |
| DEV-01 | Developer API keys create/list/detail (revocable) and scoped usage.                 | P1       |
| DEV-02 | Webhook endpoints CRUD with delivery records and status.                            | P1       |
| DEV-03 | Developer actions restricted to Owner/Admin.                                        | P1       |

### 9.14 Billing, Plans, Trials, Payments & Coupons

| ID      | Requirement                                                                                                                                                                                                                                                                                                                                        | Priority |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| BILL-01 | Public catalog and plans endpoint expose active public plans and trial configuration (trial days, card requirement, currency USD).                                                                                                                                                                                                                 | P0       |
| BILL-02 | All prices are USD. Public monthly plans: **Solo $19/mo** (1 seat, 200,000 AI tokens/mo, 20,000/day), **Business $49/mo** (10 seats, 1,000,000/mo, 100,000/day), **Agency $99/mo** (25 seats, 3,000,000/mo, 300,000/day). Public annual plans (`solo_annual`, `business_annual`, `agency_annual`): **$190/yr**, **$490/yr**, **$990/yr** (10× monthly, two months free), same seats/token limits, interval `year`. Legacy plans remain hidden. | P0       |
| BILL-03 | 30-day free trial, no card required by default (`TRIAL_DAYS=30`, `TRIAL_REQUIRES_CARD=False`). Trial starts on signup/first subscription; subscription status `trialing` with `trial_end`.                                                                                                                                                         | P0       |
| BILL-04 | Subscription payload includes live `trial_days_left` and `is_trial_expired`; billing UI shows a live countdown badge and an expired state prompting plan selection. Billing data refreshes every 15s.                                                                                                                                              | P0       |
| BILL-05 | After trial expiry, continued use requires an active paid subscription; expired trials are identified and access is limited accordingly.                                                                                                                                                                                                           | P0       |
| BILL-06 | Online payments via WinAggregator/Winlib: `POST /billing/payments/` creates an idempotent `PaymentIntent` (MTN MoMo, Orange Money, or card), returns instructions/client secret, and `GET /billing/payments/<id>/` polls status.                                                                                                                   | P0       |
| BILL-07 | Checkout clearly tells the user they are paying **Novixa AI through WINLIB**; placeholders use `077xxxxxxx` (Orange) and `088xxxxxxx` (MTN). Test numbers: Orange `0775592486`, MTN `0881031901`.                                                                                                                                                  | P0       |
| BILL-08 | Card checkout uses Stripe Payment Element with Winlib's `client_secret`/`publishable_key`. Provider failure reasons (e.g., insufficient funds, low balance/limit) are surfaced in the UI.                                                                                                                                                          | P0       |
| BILL-09 | Webhooks (Winlib and Dodo) verify signatures/timestamps (Winlib `X-Winlib-Timestamp`, `X-Winlib-Signature`) against the raw body; success activates subscription/invoice; replay/idempotency handled.                                                                                                                                              | P0       |
| BILL-10 | Manual payment requests (MoMo/Orange): instructions, create request, submit proof/reference; admin approves/rejects. Approved requests activate the subscription.                                                                                                                                                                                  | P1       |
| BILL-11 | Plan usage is read live from the active subscription: `/billing/usage/` and `/billing/usage/limits/` expose current plan, monthly/daily limits, used/remaining, custom daily cap, and `allowed`; refreshed live in UI.                                                                                                                             | P0       |
| BILL-12 | Invoices and receipts list and download (PDF/document endpoints) for each payment; refunds endpoint exists with validation.                                                                                                                                                                                                                        | P1       |
| BILL-13 | **Coupons — admin:** create percent-off or USD-off coupon with unique case-insensitive code, optional `max_redemptions`, optional `valid_until`; list coupons with redeemed counts; enable/disable. Admin API restricted to platform staff.                                                                                                        | P0       |
| BILL-14 | **Coupons — user redemption:** choose a package, enter code. Partial coupon returns discount and remaining amount due; full-cover coupon atomically activates the selected plan for its billing interval (30 days monthly, 365 days annual), issues a $0 invoice (`payment_provider=coupon`), cancels competing subscriptions, updates org plan, and increments redemption count under a row lock. | P0       |
| BILL-15 | Coupons cannot be redeemed if inactive, expired, or over redemption limit; errors are clear and audited. Non-admin access to admin coupon endpoints returns 403.                                                                                                                                                                                   | P0       |
| BILL-16 | Checkout/checkout-session pages and plan selection handle upgrades/downgrades without double-charging; cancellation flags `cancel_at_period_end`.                                                                                                                                                                                                  | P1       |
| BILL-17 | Billing portal endpoint provides customer self-service where provider supports it.                                                                                                                                                                                                                                                                 | P2       |
| BILL-18 | **Renewals & grace:** active subscriptions whose paid period ends are renewed by the `billing_renewals` cron job. Pending/failed renewals and manual/non-auto plans move to `past_due` with a grace window (`BILLING_GRACE_PERIOD_DAYS`, default 7); access stays entitled during grace and the subscription becomes `cancelled` after grace without payment. Owners/admins receive in-app notifications. | P0       |
| BILL-19 | **Honest Winlib renewals:** for auto-charge subscriptions with a saved provider payment method and Winlib configured, the job creates a real `PaymentIntent` (`purpose=renewal`) via Winlib using the saved mobile-money number; no fake charges. Pending intents are refreshed; success extends the subscription period for its plan interval and issues documents. If prerequisites are missing the subscription moves to `past_due` instead of pretending to charge. | P0       |
| BILL-20 | Subscription API payload exposes `plan_interval`, `plan_name`, `amount_cents`, `grace_period_ends_at`, `renewal_attempts`, and `last_renewal_error`; billing UI shows annual pricing (billed yearly, monthly-equivalent) and past-due grace messaging. | P1       |

### 9.15 Platform Admin Console

Gated by `is_staff` (`AdminGate`) and DRF `IsAdminUser`.

| ID     | Requirement                                                                                                              | Priority |
| ------ | ------------------------------------------------------------------------------------------------------------------------ | -------- |
| ADM-01 | Overview with platform KPIs (users, organisations, subscriptions, revenue, AI usage).                                    | P0       |
| ADM-02 | Users: list, create, update (including staff/superuser flags), manage status.                                            | P0       |
| ADM-03 | Organisations: list/search, inspect plan and members.                                                                    | P0       |
| ADM-04 | Subscriptions: list with plan, status, periods, trial data.                                                              | P0       |
| ADM-05 | Payments & invoices: list payments, invoices; manual payment approve/reject with reasons.                                | P0       |
| ADM-06 | AI usage: per-organisation usage and token consumption.                                                                  | P1       |
| ADM-07 | Audit logs: platform-wide view of sensitive events.                                                                      | P0       |
| ADM-08 | Coupons tab: create coupon (code, percent/USD discount, max uses), view redemption counts, enable/disable.               | P0       |
| ADM-09 | Settings: platform settings (e.g., trial/feature toggles, maintenance hints) editable and persisted (`PlatformSetting`). | P1       |
| ADM-10 | Every admin mutation is authorised server-side and recorded in audit logs.                                               | P0       |

### 9.16 Public Site, Pricing & Legal

| ID     | Requirement                                                                                                                                                                                                            | Priority |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| PUB-01 | Landing page communicates the AI-BOS value proposition, features (Command Center, AI Employees, Finance, Approvals & Audit, CRM, Workflows & Goals), 4-step how-it-works, FAQ, pricing, assisted setup form, and CTAs. | P0       |
| PUB-02 | Interactive product demo autoplays and is responsive.                                                                                                                                                                  | P1       |
| PUB-03 | Trial copy reflects the live trial length from the public catalog (30 days).                                                                                                                                           | P0       |
| PUB-04 | Pricing page lists Solo $19, Business $49, Agency $99 in USD with a Monthly/Yearly toggle (annual $190, $490, $990 — two months free), trial terms, payment methods (card, MTN MoMo, Orange Money where configured), and FAQs. | P0       |
| PUB-05 | Legal pages: privacy, terms, refund policy; about page; public booking page.                                                                                                                                           | P1       |
| PUB-06 | Public catalog data is cached briefly and reflects current plan pricing and trial settings.                                                                                                                            | P1       |

### 9.17 Business Operations & Unified Approvals

| ID      | Requirement                                                                                                                                                                                                                                   | Priority |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| OPS-01  | Business Operations workspace with summary metrics and CRUD for departments, assets, software licenses (renewal/seat tracking), contracts, and business objectives; organisation-scoped and soft-deletable.                                    | P1       |
| OPS-02  | Operations writes require Owner/Admin/Member (or module permission); reads require organisation membership; all mutations are audited.                                                                                                         | P0       |
| APR-01  | Unified approvals endpoint aggregates finance `ApprovalRequest`, HR `LeaveRequest`, procurement `PurchaseRequest`, and AI `AgentTask` into one list with source/status filters (`GET /approvals/`, `GET /approvals/summary/`).                  | P0       |
| APR-02  | Unified decisions (`POST /approvals/<source>/<id>/decide/`) require Owner/Admin/Approver, block maker–checker self-approval, route to each module's real service, and preserve backward-compatible module endpoints.                           | P0       |
| AI-01   | AI agents support per-agent memory CRUD and permission/tool scopes: empty permissions default to `read` + `prepare`, `read` gates record access, `prepare` gates drafting/recording, `execute` gates explicit execute mode, and a non-empty `tools` allowlist restricts tool categories. | P1       |
| AI-02   | AI task approvals decide linked pending finance approval requests (with role checks), log execution/failure, and never silently complete a task when the underlying finance approval fails.                                                     | P0       |

---

## 10. Cross-Cutting Requirements

### 10.1 Multi-tenancy & isolation

- Every tenant-owned table carries `organization_id`; services enforce membership before reads/writes; repository queries always filter by organisation.
- Cross-organisation references (e.g., linking a vendor bill to another org's account) are rejected.
- File exports, uploads, and AI tools resolve the organisation from the authenticated context and validate membership.

### 10.2 Money, time, and precision

- Monetary values stored as integer minor units (cents). Aggregations use integers/decimals, never binary floats.
- Billing currency is USD. Displayed amounts use a single formatter; plan prices come from stored plan records.
- All timestamps stored and compared in UTC; UI renders locale-aware relative/absolute times. Trial countdowns are computed server-side from `trial_end` at request time (`trial_days_left = ceil(seconds/86400)`), so the client always sees live values.

### 10.3 Approvals & maker–checker

- Organisation finance settings expose `maker_checker` (default **enabled**) and `admin_auto_approve_limit` (default USD 1,000) via `GET/PATCH /finance/settings/`; only Owner/Admin can change them and changes are audited. The settings UI exposes these as Finance controls.
- When enabled, an `ApprovalRequest` records entity type/ID, requested action, requester, status, and decision metadata. Owner/Admin entries above the auto-approval limit and all Accountant/Member finance entries queue for approval; Owner/Admin entries at or below the limit auto-approve.
- Only Owner/Admin/Approver roles may decide requests (`_require_approver`); insufficient-role attempts are audited as `approval.denied`.
- The requester cannot approve their own request while maker–checker is enabled; blocked self-approval attempts are audited (`approval.self_approval_blocked`). Approval applies the underlying transition atomically; rejection cancels it.
- All decisions are written to the finance audit log; pending approvals surface in dashboard insights and the proactive assistant.

### 10.4 Audit & immutability

- `AuditLog` and `FinanceAuditLog` are append-only; entries capture actor, organisation, action, entity, timestamp, and relevant metadata.
- Posted journal entries are reversed, never edited/deleted. Closed periods block posting. Issued invoices and paid documents are retained.
- Soft deletion is used for deletable business records; hard deletion is limited to administrative cleanup and respects referential integrity.

### 10.5 AI truthfulness & safety

- The assistant may only report actions that tools actually executed and returned with record IDs.
- Sensitive operations (money movement, billing changes, external sends/publishes, deletions) require explicit user action or approval; AI drafts and suggests rather than silently executing.
- Quota and usage checks gate AI calls; blocked calls return the usage-limit marker with upgrade guidance.
- Model routing and failover are transparent; errors are surfaced in human-readable form with remediation.

### 10.6 Security & privacy

- HTTPS everywhere; strict CORS/CSRF allowlists for `https://www.novixaai.site` and localhost.
- JWT access/refresh with rotation; sessions revocable; 2FA available.
- Secrets live only in `.env`/Vercel env and are never committed (Winlib keys, webhook secret, OpenRouter key, Google client secrets, SMTP, DB URL).
- Webhook signatures are verified against raw request bodies before parsing.
- Rate limiting on OTP request/verify attempts; hashed, single-use OTP codes.
- Passwords never logged; API errors avoid leaking internal details or account existence.
- PII handling aligns with the privacy policy; admin access is staff-gated and audited.

### 10.7 Performance, reliability & observability

- API serverless cold-start aware; AI calls bounded by request/total timeouts; long jobs offloaded to Celery/document jobs.
- Health endpoint `/api/v1/health/` reports API version, timestamp, DB and cache checks (used by uptime monitors).
- Next.js proxies API calls to avoid ISP/CORS issues; failed requests are logged and surfaced with actionable messages.
- Exports and file work stream binary responses with correct headers; large uploads rejected early.
- Frontend queries use TanStack Query caching, focus refetch, and explicit polling for live data (notifications 15s, billing/usage 15s, analytics 15s, payment status 5s while pending).

### 10.8 Accessibility & responsiveness

- Semantic headings, labelled form controls, focus-visible rings, keyboard-operable menus/dialogs.
- Responsive layouts from 360px mobile through desktop; grouped sidebar collapses to mobile sheet; notification permission works on mobile browsers.
- Light/dark theme support via `next-themes`; loading skeletons and empty states for every list.

---

## 11. Plans, Quotas & Trial Policy

| Plan              | Price     | Seats | Monthly AI tokens | Daily AI tokens | Public            |
| ----------------- | --------- | ----- | ----------------- | --------------- | ----------------- |
| Solo              | $19 / mo  | 1     | 200,000           | 20,000          | Yes               |
| Solo Annual       | $190 / yr | 1     | 200,000           | 20,000          | Yes               |
| Business          | $49 / mo  | 10    | 1,000,000         | 100,000         | Yes (highlighted) |
| Business Annual   | $490 / yr | 10    | 1,000,000         | 100,000         | Yes (highlighted) |
| Agency            | $99 / mo  | 25    | 3,000,000         | 300,000         | Yes               |
| Agency Annual     | $990 / yr | 25    | 3,000,000         | 300,000         | Yes               |
| Starter (legacy)  | $29 / mo  | 5     | plan defaults     | plan defaults   | No                |
| Pro (legacy)      | $99 / mo  | 25    | plan defaults     | plan defaults   | No                |
| Business (legacy) | $299 / mo | 100   | plan defaults     | plan defaults   | No                |

**Trial.** 30 days, no card required by default, full feature access during trial. `TRIAL_DAYS` and `TRIAL_REQUIRES_CARD` configure the policy. Trial request limits and free-tier limits (`TRIAL_AI_REQUEST_LIMIT`, `FREE_AI_REQUEST_LIMIT`, `FREE_AI_MAX_TOKENS`) protect provider cost. On expiry the workspace data remains; continued use requires a paid plan or a coupon-issued subscription. Existing trials retain their original end date.

**Annual billing.** Annual plans are separate plan codes (`solo_annual`, `business_annual`, `agency_annual`) with interval `year` and price equal to 10× the monthly price (two months free). Periods are computed from the plan interval (monthly ≈ 30 days, annual ≈ 365 days) across trials, checkouts, coupons, manual payments, and renewals.

**Grace & renewals.** The `billing_renewals` cron job checks active subscriptions whose period ended. Auto-charge subscriptions attempt a real Winlib collection via a `purpose=renewal` `PaymentIntent` when a saved payment method and Winlib are available; others move to `past_due` with a grace deadline (`BILLING_GRACE_PERIOD_DAYS`, default 7). During grace the workspace remains entitled; if grace expires without payment the subscription becomes `cancelled`. Renewal attempts are honest and never fabricated; failures record `last_renewal_error` and notify owners/admins.

**Token quotas.** Effective monthly/daily limits come from plan `features.ai_tokens` / `ai_tokens_daily`, falling back to `PLAN_TOKEN_LIMITS` per plan code; env caps (`AI_MONTHLY_TOKEN_LIMIT`, `AI_DAILY_TOKEN_LIMIT`) can impose a lower ceiling. Owner-set daily caps override downward only. `PaymentIntent` is idempotent per reference to prevent duplicate charges; webhook replays are safe.

---

## 12. Integrations & Configuration Matrix

| Integration            | Purpose                                                               | Key env vars                                                                                                                                                                   | Live status                                                                  |
| ---------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| PostgreSQL + pgvector  | Primary DB, embeddings                                                | `DATABASE_URL`, `USE_PGVECTOR`                                                                                                                                                 | Live (Neon)                                                                  |
| Redis / Celery         | Cache, broker, beat                                                   | `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `CACHE_URL`                                                                                                         | Live                                                                         |
| OpenRouter             | Chat LLM rotation/failover + images                                   | `OPENAI_API_KEY`, `OPENAI_BASE_URL=https://openrouter.ai/api/v1`, `AI_DEFAULT_MODEL`, `AI_FALLBACK_MODELS`, `AI_IMAGE_MODEL`, `AI_REQUEST_TIMEOUT`, `AI_TOTAL_TIMEOUT_SECONDS` | Chat live; images blocked on credits (402)                                   |
| Winlib / WinAggregator | Mobile money (MTN/Orange), card intents, SMS OTP, admin SMS, webhooks | `WINLIB_API_KEY`, `WINLIB_BASE_URL`, `WINLIB_WEBHOOK_SECRET`, `WINLIB_SMS_SENDER_ID`, `ADMIN_NOTIFICATION_PHONE`                                                               | Live (webhook verified)                                                      |
| Google Sign-In         | OAuth login                                                           | `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `NEXT_PUBLIC_GOOGLE_CLIENT_ID`, `FRONTEND_URL`                                                                         | Live                                                                         |
| Google Calendar + Meet | Connect calendar, create events with Meet link + reminders            | `GOOGLE_CALENDAR_CLIENT_ID`, `GOOGLE_CALENDAR_CLIENT_SECRET` (default to sign-in client), redirect `https://www.novixaai.site/calendar/callback`                               | Functional; consent screen Testing (add test users or publish/verify)        |
| Gmail                  | Read/search, AI draft, send, reply                                    | same Google client + redirect `/calendar/callback` (service suffix in state)                                                                                                   | Functional; restricted scopes need Google verification + CASA for public use |
| GitHub OAuth           | Alternative login                                                     | `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, `NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID`                                                                                   | Configurable                                                                 |
| SMTP                   | Transactional email                                                   | `EMAIL_HOST*`, `DEFAULT_FROM_EMAIL`                                                                                                                                            | Recommended in prod                                                          |
| Meta Graph / WhatsApp  | Social publishing, WhatsApp                                           | `META_GRAPH_ACCESS_TOKEN`, `META_WHATSAPP_PHONE_NUMBER_ID`, `META_WHATSAPP_DEFAULT_TO`                                                                                         | Pending credentials                                                          |
| Dodo Payments          | Legacy/alternate card checkout + webhook                              | Dodo keys                                                                                                                                                                      | Supported endpoint retained                                                  |
| Stripe (via Winlib)    | Card Payment Element                                                  | publishable key + client secret returned by Winlib                                                                                                                             | Live intent creation                                                         |
| Frontend proxy         | Same-origin API access                                                | `NEXT_PUBLIC_API_URL=/api/v1`, `API_PROXY_TARGET`, `NEXT_PUBLIC_APP_URL`                                                                                                       | Live                                                                         |

### 12.1 Google OAuth operational notes

- Sign-in client (`646850599765-…`) and Calendar/Gmail client (`174731583460-…`, project `novixa-ai`) can differ; Calendar/Gmail falls back to the sign-in client when unset.
- Authorized redirect URI for Calendar and Gmail: `https://www.novixaai.site/calendar/callback`. Authorized JS origins: `https://www.novixaai.site`, `https://novixaai.site`, `http://localhost:3000`.
- While the OAuth consent screen is in **Testing**, only listed test users can consent; error `403 access_denied` is shown to others. Publishing moves the app to production immediately with an unverified-app warning (~100-user cap for sensitive scopes). Full verification: Calendar 1–4 weeks; Gmail restricted scopes add a CASA security assessment (several weeks to months).
- Callback page maps provider errors to clear user-facing messages.

### 12.2 Winlib operational notes

- Payments show clearly that the user is paying Novixa AI through WINLIB; Orange placeholder `077xxxxxxx`, MTN placeholder `088xxxxxxx`.
- Test numbers: Orange `0775592486`, MTN `0881031901`. Live tests returned provider insufficient-funds/low-limit errors which are surfaced verbatim in the UI.
- Live webhook verified 200 with signature/timestamp validation on raw body.
- Winlib balance query supported for operational checks.

---

## 13. API Surface (v1)

All endpoints under `/api/v1/`, JSON unless noted, JWT bearer auth except public/auth endpoints. OpenAPI: `/api/schema/`, Swagger `/api/docs/`, ReDoc `/api/redoc/`.

| Prefix                         | Capability                                                                                                                                                                                                                                                                                                                                                              |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `/health/`                     | Health check (DB + cache)                                                                                                                                                                                                                                                                                                                                               |
| `/auth/`                       | Register, login, phone OTP request/verify, Google social, refresh, me, password change, avatar, 2FA setup/confirm/disable, sessions list/revoke                                                                                                                                                                                                                         |
| `/organizations/`              | Bootstrap, CRUD, logo, members, invitations                                                                                                                                                                                                                                                                                                                             |
| `/dashboard/`                  | Overview (alias `stats`), activity, usage, insights, notifications (list/read/read-all)                                                                                                                                                                                                                                                                                 |
| `/notifications/`              | Notification list, read, read-all (mounted separately)                                                                                                                                                                                                                                                                                                                  |
| `/assistant/`                  | Model info, conversations (org-scoped history with `kind`/`model`/`preview`; send responses include the conversation), messages, streaming, uploads, voice/transcribe (recorded audio → text), voice/speak (text → speech audio). Voice input works in Assistant, Knowledge chat, and Command Center. Within-conversation history and recent related chats are recalled into prompts. |
| `/knowledge/`                  | Documents, chunks/search, conversations (same history metadata), messages. Prior turns in the conversation are recalled so follow-ups resolve.                                                                                                                                                                                                          |
| `/ai/`                         | AI engine documents + search                                                                                                                                                                                                                                                                                                                                            |
| `/crm/`                        | Companies, contacts, leads/convert, opportunities, pipeline, notes, activities (AI follow-up), calls, feedback, client insights, recommendations                                                                                                                                                                                                                        |
| `/finance/`                    | Summary, AI snapshot, accounts, periods/close, journals/reverse, income, expenses, budgets, invoices/send/payments, vendors, bills/approve/payments, petty cash/vouchers/disburse/replenish, bank accounts/transactions, reconciliation/suggest/complete/match, tax rates, approvals/decision, audit logs, statements (trial balance, income, balance sheet, cash flow) |
| `/support/`                    | Channels, tickets, messages, AI reply, assign, stats                                                                                                                                                                                                                                                                                                                    |
| `/marketing/`                  | Assets, generate, campaigns, social connections/posts, Facebook ads, setup requests                                                                                                                                                                                                                                                                                     |
| `/documents/`                  | Studio documents, jobs                                                                                                                                                                                                                                                                                                                                                  |
| `/reports/`                    | List/create, generate, templates, detail                                                                                                                                                                                                                                                                                                                                |
| `/meetings/`                   | Meetings, create-link, reminders, calendar connections/connect/callback/events, booking links, public booking                                                                                                                                                                                                                                                           |
| `/email/`                      | Gmail connect/callback/status, messages list/detail, send, AI draft                                                                                                                                                                                                                                                                                                     |
| `/agents/`                     | Catalog, employee catalog/CRUD/seed, agents CRUD/run/runs, tasks CRUD/execute/approve, command (bounded model calls rotating through configured chat models — nvidia/nemotron-3.5-super-vl primary with prime-intellect/intellect-4, google/gemma-4-31b-it, google/gemma-4-26b-a4b-it and other fallbacks; unavailable/empty models fall through to the next; structured markdown replies; recent activity recalled into context), goals, performance. Command Center history rows reopen the stored task result for continuation.                                                                                                                                                                                                                                                      |
| `/billing/`                    | Catalog, plans, start-trial (cardless when `TRIAL_REQUIRES_CARD=False`), subscription, checkout (falls back to a cardless trial when Dodo is unconfigured), attach-card, update-payment-method (mobile money `mtn_momo:<phone>`/`orange_money:<phone>` or stub card; enables auto-charge), cancel-subscription (at period end), reactivate-subscription (undoes a scheduled cancellation), portal, invoices/documents, coupons validate/redeem, refunds, usage, usage/limits, webhooks (Dodo, Winlib), payments create/status, manual payments instructions/create/submit. Expired trials auto-charge via Winlib when a mobile-money method is stored; renewals run automatically for stored methods and sit in the grace window until confirmed. |
| `/exports/`                    | File (pdf/docx/pptx), image (PNG templates), ai-image                                                                                                                                                                                                                                                                                                                   |
| `/admin/`                      | Users, user detail, organisations, subscriptions, payments, invoices, manual payments + approve/reject, analytics overview, AI usage, audit logs, settings, coupons + detail                                                                                                                                                                                            |
| `/analytics/`                  | Public events, overview, revenue, mrr, arr, retention, churn, ai-usage, performance, satisfaction                                                                                                                                                                                                                                                                       |
| `/security/`                   | Audit logs, backups, status                                                                                                                                                                                                                                                                                                                                             |
| `/webhooks/`, `/api-keys/`     | Developer webhook endpoints/deliveries, API keys                                                                                                                                                                                                                                                                                                                        |
| `/workflows/`, `/automations/` | Workflow CRUD/node-types/validate/publish/run/runs; automation runs/trigger                                                                                                                                                                                                                                                                                             |

**Error conventions.** Domain exceptions map to consistent HTTP codes: 400 validation, 401 unauthenticated/invalid OTP, 403 permission/role, 404 not found, 409 conflict/idempotency, 402 provider credits, 429 quota/rate limit, 502/503 provider unavailable. Error payloads include stable machine codes (e.g., `invalid_otp`, `oauth_not_configured`) and human-readable messages where safe.

---

## 14. Data Model Overview

- **Base patterns:** UUID PKs, `created_at`/`updated_at`, tenant FK `organization` with indexed composite lookups (e.g., `organization_id, status`).
- **Financial integrity:** journal entries link to lines with debit/credit cents; source documents (income, expense, invoice, bill, voucher) reference journal entries and counterparties; approvals reference the target entity; audit logs are append-only.
- **AI accounting:** `AiUsageRecord` stores per-request/model token usage tied to organisation/user; `UsageRecord` stores billing-period counters; `Notification` holds per-user alerts with `read_at`.
- **Integrations:** `CalendarConnection` and `GmailConnection` store encrypted/opaque OAuth tokens per user/organisation and scopes; `PaymentIntent`/`PaymentEvent` track provider references and idempotency; `SocialConnection` stores provider credentials/IDs.
- **Indexing:** status, date, organisation, and foreign keys indexed for list endpoints; pgvector index for embeddings when enabled.
- **Migrations:** versioned Django migrations; latest billing migration `0008_coupon_is_active`.

---

## 15. Non-Functional Requirements

| Category            | Requirement                                                                                                                                                                                                              |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Security**        | TLS 1.2+, hashed passwords, JWT rotation, signed webhooks (raw-body verification), CSRF/CORS allowlists, OTP hashing, secrets never in repo, admin endpoints staff-only, audit of sensitive mutations.                   |
| **Privacy**         | Data scoped to organisation; AI provider calls carry only necessary context; privacy/terms/refund pages published; retention consistent with policy.                                                                     |
| **Performance**     | Dashboard/overview p95 < 1.5s warm; list endpoints paginated/limited; AI timeouts 30s per request / 45s total; exports generated within a few seconds for typical documents; images rendered server-side at fixed sizes. |
| **Availability**    | Target 99.5% monthly; health checks; provider failover for AI models; graceful degradation to honest errors when optional integrations are down.                                                                         |
| **Scalability**     | Stateless API on serverless; Neon pooling; Redis caching for plans/catalog; Celery for heavy async work; pgvector for semantic search.                                                                                   |
| **Reliability**     | Idempotent payment creation and webhook processing; atomic transactions for activation/coupon redemption; post-commit admin SMS; no fake success responses.                                                              |
| **Observability**   | Structured logging, health checks, provider failure reasons surfaced, audit logs for money/access, Sentry optional.                                                                                                      |
| **Accessibility**   | WCAG 2.1 AA-minded semantics, keyboard navigation, focus rings, labelled controls, colour contrast via theme tokens.                                                                                                     |
| **Compatibility**   | Latest two versions of Chrome, Safari, Firefox, Edge; iOS Safari and Android Chrome; responsive 360px+.                                                                                                                  |
| **Maintainability** | Clean Architecture, typed TypeScript, Ruff/Mypy, ESLint/Prettier, Conventional Commits, pre-commit hooks, tests (Pytest/Vitest/Playwright).                                                                              |
| **Localization**    | English UI; USD pricing; UTC storage; locale-aware date/number display; phone inputs accept local formats (e.g., `077xxxxxxx`, `088xxxxxxx`).                                                                            |

---

## 16. Key User Journeys & Acceptance Scenarios

### 16.1 Signup → trial → first value

1. Visitor starts 30-day trial from landing/pricing or registers with email, Google, or phone OTP.
2. Account + default organisation + trialing subscription created; admin receives signup SMS with name, org, subscription, date.
3. Onboarding captures business context; dashboard loads real (empty) state, proactive insights point to profile/knowledge setup.
4. User hires AI employees, asks the Command Center to add a client or record income; record is created and visible in CRM/Finance.
5. Billing shows live "N days left" badge; usage shows plan limits.

**Acceptance:** new org sees `status=trialing`, `trial_days_left=30`, `payment_method` unset; client creation via command returns `completed` with a record ID queryable in CRM.

### 16.2 Finance maker–checker

1. Accountant records an expense requiring approval (or maker–checker enabled).
2. Expense/journal saved pending; approval appears in Approvals and dashboard insights; proactive assistant surfaces it.
3. A second authorised user approves; underlying posting applied atomically; audit log records requester and approver; requester attempting self-approval is blocked.

### 16.3 Subscription payment via mobile money

1. Owner opens Billing, selects plan, sees USD price and "paying Novixa AI through WINLIB".
2. Enters Orange (`077xxxxxxx`) or MTN (`088xxxxxxx`) number; creates payment intent (idempotent).
3. Status polls; provider push completes; signed webhook activates subscription and issues paid invoice; UI reflects active plan and refreshed token limits.
4. On failure (e.g., insufficient funds), the provider reason is displayed and no subscription is activated.

### 16.4 Coupon clears subscription

1. Admin creates `LAUNCH100` (100% off, max 1 use) in Admin Console → Coupons.
2. User opens Billing → Redeem a coupon, selects package, applies code.
3. Response `fully_covered=true`, `amount_due_cents=0`; subscription active for 30 days; $0 invoice/receipt issued; redemption count incremented.
4. Second redemption fails with limit error; disabling coupon blocks further use; non-admin cannot access admin coupon endpoints.

### 16.5 Meeting with Google Meet

1. User connects Google Calendar (OAuth consent) if not connected.
2. Creates meeting, chooses Google Meet; Novixa creates a real Calendar event with Meet conference link, attendees, and reminders.
3. If Calendar is not connected, a clear actionable error explains how to connect; no fake link is produced.
4. User generates a presentation PPTX from the meeting dialog.

### 16.6 Gmail workflow

1. User connects Gmail; status shows connected inbox.
2. Lists/searches messages, opens a thread, requests an AI draft, edits, sends or replies.
3. Provider errors (expired token, revoked access, misconfigured scopes) are surfaced with remediation; nothing is reported sent unless Gmail accepted it.

### 16.7 Proactive assistance & device notifications

1. User enables device notifications from the bell menu (or the one-time prompt).
2. A new unread notification (task, approval, payment) is created; within 15s polling, the user receives an in-app toast and native OS notification; bell unread badge increments.
3. Dashboard insights popup appears every 15s (10s on relevant sections) with a link to the relevant section and can be dismissed.

### 16.8 Staff added with scoped access

1. Owner goes to Settings → Team & access, adds staff by email, selects role.
2. Account is created if missing with a one-time temporary password; invitation/sharing details shown.
3. Staff logs in, sees role-appropriate navigation; finance read succeeds for a permitted role; admin-only billing mutation returns 403. Owner cannot remove the last owner.

---

## 17. Edge Cases & Error Handling

| Scenario                                            | Expected behaviour                                                                                    |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Duplicate signup email / phone                      | Clear validation error; existing account can sign in; no duplicate org.                               |
| OTP expired, wrong, or too many attempts            | `401 invalid_otp`; request limit message; no account created until verified.                          |
| Google/Gmail/Calendar OAuth denied or misconfigured | Readable message mapping (access denied, unverified app, missing config `503 oauth_not_configured`).  |
| Calendar not connected when creating Meet link      | Explicit error; meeting saved without fake link.                                                      |
| AI provider outage / all models fail                | Fail over across models; if all fail, actionable error; no fabricated answer.                         |
| AI credits exhausted / image 402                    | Actionable message to add OpenRouter credits; rest of app unaffected.                                 |
| AI token quota reached                              | `[usage-limit]` marker opened as dialog; shows used/limit, upgrade link, and owner daily cap control. |
| Upload > 4 MB knowledge file                        | Client-side rejection with clear message; no bare 413.                                                |
| Payment provider insufficient funds / low limit     | Provider reason shown; intent remains unpaid; no subscription change.                                 |
| Duplicate payment request                           | Idempotency returns existing intent; webhook replay ignored safely.                                   |
| Coupon expired/disabled/limit reached               | 400 with specific reason; no subscription change.                                                     |
| Coupon partial coverage                             | Returns discount + amount due; user completes payment via mobile money/card.                          |
| Trial expiry                                        | `is_trial_expired=true`, status trialing → prompt to choose plan; usage gating per policy.            |
| Last owner demotion/removal                         | Rejected with clear message.                                                                          |
| Non-member access to org resource                   | 403/404 without leaking existence.                                                                    |
| Closed accounting period                            | Posting rejected.                                                                                     |
| Self-approval when maker–checker on                 | Rejected; audit-logged attempt where applicable.                                                      |
| Meta/social publish when not configured             | Truthful error; never reports success.                                                                |
| Webhook signature mismatch                          | 401/403; event not processed.                                                                         |
| API unreachable / proxy error                       | Frontend shows retryable error state; health endpoint used for diagnostics.                           |

---

## 18. Analytics & Instrumentation

**Product events (customer):** signup, onboarding complete, first conversation, command executed, record created, export generated, meeting created, email sent, approval requested/decided, payment attempted/succeeded/failed, coupon redeemed, trial expiry reached, upgrade to paid.

**Platform (admin):** active users/orgs, subscription status distribution, MRR/ARR, payment success rate and provider failure reasons, AI usage by org/model, coupon redemptions, audit events, ticket stats.

**Marketing:** public page views and CTA events via `/analytics/events/`; landing/demo engagement; trial starts.

**Operational dashboards:** health checks (`/health/`), Vercel logs, provider webhook delivery logs, pending approvals count, pending manual payments, trial-expiring-soon cohort.

---

## 19. Risks, Dependencies & Mitigations

| Risk                                                       | Impact                                                                           | Mitigation / Status                                                                                          |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Google OAuth verification delays (Gmail restricted scopes) | Gmail unavailable to public users until verified; Calendar limited while Testing | Add test users now; publish consent screen; submit verification and budget for CASA timeline.                |
| OpenRouter free/credit limits                              | AI chat failover may degrade; image generation 402                               | Multi-model rotation with failover; usage quotas; add credits for images.                                    |
| Payment provider failures / low wallet balance             | Checkout failure                                                                 | Surface provider reasons; support card + manual payment fallback; idempotent intents; signed webhooks.       |
| Webhook spoofing                                           | Unauthorised subscription activation                                             | Signature + timestamp verification on raw body; secret only in env.                                          |
| AI hallucination / unsafe actions                          | Wrong records or financial loss                                                  | Grounding, deterministic intents, approval gates, no silent money movement, audit logs.                      |
| Cross-tenant data leak                                     | Trust and compliance breach                                                      | Mandatory organisation scoping in services/repositories; staff-only admin APIs; test coverage for isolation. |
| Trial abuse                                                | Cost leakage                                                                     | 30-day policy, quotas, OTP verification, admin SMS visibility, coupon controls.                              |
| Vercel Git auto-deploy downtime                            | Delayed releases                                                                 | Manual `vercel --prod` works; connect Git integration in dashboards.                                         |
| Legacy Render resources                                    | Confusion/cost                                                                   | Cleanup pending dashboard access.                                                                            |
| Free model availability changes                            | Chat degradation                                                                 | Settings-driven model list; fallbacks configurable without code changes.                                     |
| Meta API policy/credentials                                | Social publishing unavailable                                                    | Feature truthfully reports unconfigured state; credentials required.                                         |

---

## 20. Roadmap & Open Items

### Phase 2 shipped (in production migration queue)

- Business Operations workspace (`/operations`): departments, assets, licenses, contracts, objectives.
- Unified Approvals Center (`/approvals`): finance, HR, procurement, AI tasks with role-checked decisions and maker–checker.
- Real workflow graph execution: branching, retries, notifications, tasks, CRM, AI generation, approval-gated email, SSRF-safe HTTP.
- AI agent memory and permission/tool scope enforcement; approved AI tasks decide linked finance approvals.
- Honest analytics (real DB values or explicit unavailable states; 12-month paid-invoice revenue) and honest Meta ad insights with external ad ID linking.
- Workflow builder node palette, True/False condition handles, and config inspector.

### Immediate / operational

1. Set `META_APP_ID`/`META_APP_SECRET` in Vercel production, add redirect URI `https://www.novixaai.site/marketing/callback`, complete Meta App Review/Advanced Access, switch Live mode, Business Verification.
2. Add Google test users or publish OAuth consent screen; submit Calendar verification and Gmail/CASA verification.
3. Add OpenRouter credits and verify AI image generation live.
4. Configure Sentry DSN/org/project/auth token and verify events/source maps.
5. Confirm Winlib recurring/stored-method renewals; otherwise keep manual payment follow-up for `past_due`.
6. Connect Vercel Git auto-deploy; decommission legacy Render service/DB.

### Near-term enhancements

- Expand Command Center deterministic intents to cover creative assets, calendar events, Gmail drafts/sends, and PPTX generation directly from chat.
- Fine-grained staff permission overrides per member beyond Owner/Admin/Member roles.
- Scheduled/automated trial-expiry reminders (in-app + email) and dunning retries.
- End-to-end automated regression suite for billing/webhooks/coupons and Google integrations.
- Real-time server push transport (WebSocket/SSE) in place of polling if scale requires.

### Product expansion

- Multi-currency reporting for customer finance (Novixa billing stays USD).
- Advanced reconciliation auto-matching rules and bank feed imports.
- Richer workflow node library (finance actions, approval-gated CRM deletes, etc.).
- Deeper HR/Projects/Procurement/Compliance templates and cross-module automations.
- Mobile/PWA installable experience with push notifications (iOS web push).

---

## 21. Appendices

### 21.1 Route map (web)

- **Public:** `/` (landing), `/pricing`, `/about`, `/privacy`, `/terms`, `/refund-policy`, `/book/[slug]`
- **Auth:** `/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email`, `/two-factor`, `/invite`, `/onboarding`, `/auth/callback/google`, `/auth/callback/github`, `/calendar/callback`
- **Dashboard:** `/dashboard`, `/command-center`, `/ai-employees`, `/goals`, `/agents`, `/assistant`, `/operations`, `/finance`, `/finance/accounting`, `/budgets`, `/invoices`, `/vendors`, `/petty-cash`, `/reconciliation`, `/approvals`, `/crm`, `/support`, `/marketing`, `/marketing/callback`, `/creative`, `/hr`, `/projects`, `/procurement`, `/compliance`, `/integrations`, `/departments/[department]`, `/workflows`, `/workflows/[id]`, `/workflows/[id]/builder`, `/automations`, `/knowledge`, `/documents`, `/email`, `/meetings`, `/reports`, `/analytics`, `/billing`, `/billing/checkout/[sessionId]`, `/security`, `/developer`, `/settings`, `/admin`

### 21.2 Key environment variables (reference)

| Area       | Variables                                                                                                                                                                                                                                                                                                                                                                              |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Core       | `SECRET_KEY`, `JWT_SIGNING_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`                                                                                                                                                                                                                                                              |
| Infra      | `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `CACHE_URL`, `USE_PGVECTOR`                                                                                                                                                                                                                                                                                 |
| Web        | `NEXT_PUBLIC_API_URL`, `API_PROXY_TARGET`, `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_DEMO_MODE`, `NEXT_PUBLIC_GOOGLE_CLIENT_ID`, `NEXT_PUBLIC_GITHUB_OAUTH_CLIENT_ID`                                                                                                                                                                                                                        |
| AI         | `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `AI_DEFAULT_PROVIDER`, `AI_DEFAULT_MODEL`, `AI_FALLBACK_MODELS`, `AI_IMAGE_MODEL`, `AI_MAX_TOKENS`, `AI_REASONING_EFFORT`, `AI_REQUEST_TIMEOUT`, `AI_TOTAL_TIMEOUT_SECONDS`, `FREE_AI_REQUEST_LIMIT`, `FREE_AI_MAX_TOKENS`, `TRIAL_AI_REQUEST_LIMIT`, `AI_MONTHLY_TOKEN_LIMIT`, `AI_DAILY_TOKEN_LIMIT`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` |
| Billing    | `TRIAL_DAYS`, `TRIAL_REQUIRES_CARD`, `WINLIB_API_KEY`, `WINLIB_BASE_URL`, `WINLIB_WEBHOOK_SECRET`, `WINLIB_TIMEOUT`, Winlib/Stripe/Dodo keys as configured                                                                                                                                                                                                                             |
| SMS        | `WINLIB_SMS_SENDER_ID`, `ADMIN_NOTIFICATION_PHONE`                                                                                                                                                                                                                                                                                                                                     |
| Google     | `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_CALENDAR_CLIENT_ID`, `GOOGLE_CALENDAR_CLIENT_SECRET`                                                                                                                                                                                                                                                                   |
| GitHub     | `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`                                                                                                                                                                                                                                                                                                                                 |
| Email/SMTP | `EMAIL_HOST*`, `DEFAULT_FROM_EMAIL`, `SETUP_NOTIFICATION_EMAIL`                                                                                                                                                                                                                                                                                                                        |
| Meta       | `META_APP_ID`, `META_APP_SECRET`, `META_OAUTH_REDIRECT_URI`, `META_CONFIG_ID`, `META_OAUTH_SCOPES`, `META_GRAPH_ACCESS_TOKEN`, `META_WHATSAPP_PHONE_NUMBER_ID`, `META_WHATSAPP_DEFAULT_TO`, `META_GRAPH_VERSION`                                                                                                                                                                     |
| Observability | `SENTRY_DSN`, `SENTRY_ENVIRONMENT`                                                                                                                                                                                                                                                                                                                                              |

### 21.3 Glossary

| Term                | Meaning                                                                                 |
| ------------------- | --------------------------------------------------------------------------------------- |
| AI-BOS              | AI Business Operating System — one workspace for finance, CRM, ops, and AI employees.   |
| Maker–checker       | Control requiring a different user to approve a sensitive request before it is applied. |
| Command Center      | Natural-language interface that routes requests and executes deterministic actions.     |
| AI Employee         | Configurable role-based agent scoped to a department with a prompt and tasks.           |
| Proactive assistant | Scheduled popup surfacing real pending work with actionable links.                      |
| PaymentIntent       | Idempotent Winlib payment record (mobile money or card) with status polling.            |
| Trial               | 30-day free period on a plan; live countdown/expiry exposed to UI.                      |
| Coupon              | Admin-issued percent/USD discount; 100% coupon clears subscription and payment.         |
| NovaPulse           | Dashboard layout style with key metrics, activity, and AI rail.                         |

### 21.4 Definition of Done (per requirement)

1. Server-side authorisation and organisation scoping implemented and tested.
2. UI states covered: loading, empty, error, success, mobile.
3. Money/time/AI invariants respected; relevant audit entries written.
4. Tests added/updated (pytest for services/API; typecheck/lint/build for web).
5. Live verification against production for P0 changes; provider failure paths checked.
6. Documentation (`docs/PRD.md`, `INTEGRATIONS.md`, `DEPLOYMENT.md`) updated where behaviour or configuration changes.
