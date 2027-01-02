# Novixa Database Schema (Specification)

## Conventions
- Primary keys: UUID (`BaseModel`).
- Timestamps: `created_at`, `updated_at` on base models.
- Tenancy: business rows carry `organization` FK; access is membership-scoped.
- Money: `Decimal` (typically 18,2). Billing is USD-only; org `base_currency` is for org records/reporting.
- Soft deletion where implemented (e.g. finance records use `is_deleted`).
- Audit/immutability: finance audit logs and approval decisions are recorded; posted financial records follow maker-checker rules.

## Core Identity/Tenancy
- **accounts.User**: email-based user.
- **organizations.Organization**: name/slug/owner, localization (`country`, `base_currency`, `timezone`, `financial_year_start_month`), settings.
- **organizations.Membership**: user + organization + role (`owner/admin/member/accountant/approver/viewer`).
- **organizations.Invite**: org invite by email/role/token/status.
- **organizations.OrganizationRole**: org-scoped custom role with permission keys; `Membership.custom_role` FK overrides legacy role permissions only when assigned.

## Finance
- **Account** (COA), **JournalEntry/JournalLine** (double-entry), **Income**, **Expense**, **Invoice/InvoiceItem**, **Bill/BillPayment**, **Vendor**, **Budget/BudgetLine**, **TaxRate**, **BankAccount/BankTransaction**, **ApprovalRequest**, **FinanceAuditLog**.
- **ExchangeRate**: manual org FX assumption (`base_currency`, `quote_currency`, `rate`, `effective_date`, source/notes).
- Key relations: transactions link to org, optional account/contact/vendor/invoice; approvals reference entity/type/status.

## CRM / Sales
- **Company, Contact, Lead, Opportunity** (org-scoped). Opportunities carry amount/stage.

## HR
- **Employee, LeaveRequest, PayrollRun/PayrollRecord** (org-scoped). Leave has approval/status.

## Projects / Operations
- **Project, ProjectTask** (org-scoped, assignee/status/dates).
- **Operations** app provides operational summaries over real records.

## Procurement / Inventory
- **PurchaseRequest**: PR with quantity/cost/currency, `vendor` FK (finance.Vendor) + vendor_name, status/approval.
- **PurchaseOrder**: linked PR/item/vendor, ordered/received quantities, status.
- **GoodsReceipt**: PO receipt header (received/accepted totals, receiver, notes).
- **PurchaseRequestLine, PurchaseOrderLine, GoodsReceiptLine**: additive multi-line detail; header quantity/cost aggregate the lines when present, and single-line API payloads remain supported.
- **InventoryItem, StockMovement**: stock levels/movements (receipts stock-in).
- **ProcurementRFQ, RFQQuote**: RFQ for PR, vendor quotes (amount/currency/lead_days), awarded quote.

## Documents / Knowledge / AI
- **documents.Document** (+ metadata/storage fields).
- **knowledge.KnowledgeBase/Document/Chunk/Conversation/Message**: knowledge records and chat history; messages may store `reasoning_details` for provider continuity.
- **assistant.Conversation/Message**: assistant chat history with kind/model/preview/reasoning details.
- **agents.Agent/AgentTask/AgentMemory/AIActivity**: agent profiles, tasks, memory, activity log.
- **ai_engine**: provider/model usage/supporting records (embedding fields present; migration drift may appear in dev check).

## Communications / Meetings
- **communications.Channel**: org channel (`announcement/general/department`), provider config (`none/email/sms`, external address, inbound secret).
- **communications.Message**: channel or DM message; supports external inbound metadata (`source`, `external_sender`, `external_id`), nullable sender for external ingestion.
- **communications.MessageRead**: per-user read receipt.
- **meetings.Meeting**: meeting metadata + agenda/minutes/action_items fields; timezone defaults to org timezone.

## Workflows / Reports / Billing
- **workflows.Workflow/WorkflowRun** (+ template catalog in code): workflow definitions and executions; email actions approval-gated.
- **reports.Report/ReportSchedule**: generated report content/metrics/status + approval/publish fields (`approval_status`, `approved_by`, `approved_at`, `published_at`).
- **billing** models: subscription/plan/payment/payment method state (USD billing, trial/grace metadata).

## Integrations / Analytics / Audit
- **integrations.SocialConnection/MarketingAsset** and related integration records (Meta/Google etc.).
- **analytics/marketing** metric records are real/derived; unavailable metrics represented explicitly.
- **dashboard.Notification**: in-app notifications.

## Migration Notes
- Production migrations applied through 2027-01-02 slices (finance 0002, communications 0002, procurement 0003, reports 0002, assistant/knowledge 0004, meetings 0002, organizations 0010, etc.).
- Known pre-existing dev drift: `ai_engine` embedding field deconstruction differs by environment (harmless on migrate; may appear in makemigrations check).
