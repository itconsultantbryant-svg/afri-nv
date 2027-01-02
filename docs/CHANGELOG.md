# Changelog

## 2027-01-02 — Multi-line procurement + FX/reporting UI + docs refresh

- Added additive line models (`PurchaseRequestLine`, `PurchaseOrderLine`, `GoodsReceiptLine`, migration `procurement.0004`). Optional `lines` payloads on PR/PO/receipt creation; single-line API remains backward-compatible.
- Approved PR lines are carried into the PO automatically; per-line goods receipts validate remaining quantities, reject duplicates/over-receipts, and stock accepted quantities to each line's inventory item.
- Frontend: multi-line request editor, per-line receiving form, and line details on PR/PO/GRN tables.
- Frontend: Finance FX rates card (list/create manual rates), report `metrics`/`approvalStatus` parsing, FX assumption/missing-currency display, and Approve & publish / Reject controls in Reports.
- Custom roles UI in Settings → Team members (create roles, assign/clear per member).
- Refreshed `docs/IMPLEMENTATION_ROADMAP.md` and `docs/AI_AGENT_ARCHITECTURE.md` to match deployed models and routing.

## 2027-01-02 — Custom role management UI

- Members settings now lists/creates custom roles and supports assigning or clearing a custom role per member via the org role APIs.

## 2027-01-02 — Custom roles foundation

- Added additive `OrganizationRole` model (org-scoped permission keys) and nullable `Membership.custom_role` FK.
- Permission resolver supports custom-role permissions when assigned; legacy role behavior unchanged when no custom role is set.
- Migration `organizations.0011`.

## 2027-01-02 — Multi-currency reporting FX assumptions

- Added manual `ExchangeRate` model/API (`/api/v1/finance/exchange-rates/`, owner/admin managed) for explicit FX assumptions.
- Finance/report metrics now report base currency and converted totals only when manual rates exist; missing rates return null totals with explicit missing-currency FX notes (no fabricated FX).
- Migration `finance.0002`.

## 2027-01-02 — Communications email/SMS ingestion plumbing

- Added channel provider config (none/email/sms, external address, inbound secret) and a secret-protected inbound webhook endpoint (`POST /communications/channels/{id}/inbound/`) that persists real inbound messages/notifications.
- Ingestion is honest: returns validation/permission errors when not configured or secret is invalid; no fake provider delivery. External messages store source/sender metadata.
- Migration `communications.0002`.

## 2027-01-02 — Procurement RFQ + vendor-master depth

- Added RFQ flow: create RFQ from purchase request, collect vendor quotes, compare (lowest/fastest flags), and award quote (owner/admin/approver). Award updates PR vendor/quoted amount and marks RFQ awarded.
- Linked procurement to finance vendor master (`vendor` FK on purchase requests/orders; vendor_id accepted in APIs). RFQ quote comparison endpoint exposes real quote data.
- Migration `procurement.0003`; endpoints under `/procurement/rfqs/`.

## 2027-01-02 — Composite report fan-out + publication approval

- Composite monthly performance reports now fan out by specialist domain (Finance/Sales/Operations/HR) with least-privilege read gating per agent, contributor tracking, and deterministic real-metrics fallback per section.
- Persisted composite reports are saved as `READY` drafts with `approval_status=pending_approval` (no external publication) until an owner/admin/approver publishes via `POST /reports/{id}/publish/`.
- Report model/API/serializer extended with approval/publish fields (migration `reports.0002`).

## 2027-01-02 — Chat reasoning continuity + semantic recall

- OpenRouter `reasoning_details` (signed reasoning blobs) are now extracted, bounded, stored, and replayed only on continued assistant turns where the provider supports them (Assistant + Knowledge conversations, Command Center activity turns). Migrations: `assistant.0004_message_reasoning_details`, `knowledge.0004_knowledgemessage_reasoning_details`.
- Chat/history recall upgraded from recency-only titles to deterministic semantic relevance (token-overlap ranking with recency tie-break) across prior org-scoped conversations and turns; only recorded facts are surfaced as reference context.
- Added tests for reasoning-detail normalization/replay and semantic recall selection.

## 2027-01-01 — Multi-agent composite reporting

- Specialist report metrics extended with real Finance (approved income/expense, net, receivables, overdue invoices), HR (headcount, pending leave), and Projects (portfolio/task health) sections alongside CRM, automations, marketing, support, and AI usage.
- Command Center composite requests (e.g. "monthly performance report") now fan out across Finance, Sales, Operations, and HR records and synthesize one grounded markdown report; least-privilege gating requires `read` (and `prepare` for persisting), Ask/Analyze stay ephemeral, and Create persists a `Report` (no external publication).
- Deterministic real-metrics fallback guarantees a structured answer when the AI narrative hits a provider rate-limit/credits error; provider error text is never surfaced as the report.

## 2027-01-01 — AI Meeting Assistant

- Meetings gain editable agenda, minutes, and structured action items (migration `meetings.0002`).
- `POST /meetings/<id>/generate-notes/` drafts an agenda from meeting context, or minutes + action items from an organizer-supplied transcript (JSON-parsed, plain-text fallback). Transcript use is consent-gated in UI copy; drafts are saved on the meeting only.
- `POST /meetings/<id>/action-tasks/` converts open action items into Project tasks idempotently; meeting timezone now defaults to the organization's configured timezone through the API.
- Frontend: Notes dialog per meeting (generate agenda/minutes, edit, add/check action items, create tasks, save).

## 2027-01-01 — Workflow templates

- Template catalog (`GET /workflows/templates/`) with 10 preconfigured, executable templates (onboarding, invoice/expense approvals, follow-ups, payment reminders, project/monthly reporting, meeting prep, procurement, leave routing), built only from registered node types.
- `POST /workflows/templates/<id>/apply/` creates an editable **draft** workflow in the organization (never activates); every template passes definition validation and the expense template was verified to execute (>$200 → notify + task, ≤$200 stops).
- Studio list page: template gallery with apply-and-open, real New-workflow creation, and Open-in-builder links (replacing stub toasts).

## 2027-01-01 — Communication & Collaboration Center

- New `apps.communications` module: organization channels (announcements/general/department, defaults auto-seeded), direct messages between members, per-message read receipts and unread counts.
- Announcements are owner/admin-posted and notify all members; DMs notify the recipient (existing Notification model, link `/communications`).
- Frontend: `/communications` workspace with channel + people lists, unread badges, thread view with polling, voice input in the composer, and create-channel form; sidebar nav entry added.
- Tests: channel seeding/posting/unread flow, announcement restriction + notification, DM contacts/validation, viewer read-only, department channel duplicate guard.

## 2027-01-01 — Procurement completion (PO + GRN)

- Added `PurchaseOrder` and `GoodsReceipt` models (migration `procurement.0002`).
- Approved purchase requests can now be issued as purchase orders (`POST /procurement/orders/`); the request atomically moves to Ordered.
- Goods receipts (`POST /procurement/orders/<id>/receive/`) support partial deliveries and damaged/short quantities (received vs accepted), stock inventory in with a linked `StockMovement`, and complete the order/request when accepted quantity reaches the ordered quantity. Over-receiving is rejected.
- Cancelling an unreceived order reopens its purchase request as Approved.
- Procurement summary now reports orders/open orders/receipts; frontend gains an "Orders & receipts" tab and a Create-PO action on approved requests.
- Fixed a latent bug: omitted inventory `reorder_level` stayed a string in memory and crashed `is_low_stock` comparisons.

## 2026-12-31 — Multi-model fallback + voice

- Chat rotation: `nvidia/nemotron-3.5-super-vl:free` primary with `prime-intellect/intellect-4:free`, `google/gemma-4-31b-it`, `google/gemma-4-26b-a4b-it` and others as fallbacks; unavailable/empty models fall through; per-model timeout cap so fallbacks get time.
- Voice: `POST /assistant/voice/transcribe/` and `POST /assistant/voice/speak/` (fish-audio STT/TTS with model fall-through); recording button in Assistant, Knowledge, and Command Center; Listen playback on assistant replies.

## 2026-12-29 — Billing lifecycle, chat history, agent output

- Cardless trials, checkout fallback when Dodo unconfigured, mobile-money payment-method management with auto-charge, cancel-at-period-end/reactivate semantics, Winlib auto-charge for expired trials.
- Persistent org-scoped chat history metadata (`kind`/`model`/`preview`) for Assistant and Knowledge with prior-turn recall; structured markdown agent output rendered in Command Center with clickable history.
