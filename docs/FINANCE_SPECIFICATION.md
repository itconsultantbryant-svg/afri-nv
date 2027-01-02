# Novixa Finance Specification

## Scope
Organization-scoped finance operations with auditability, approvals (maker-checker), and real reporting.

## Core Entities
- **Chart of Accounts** (`Account`): code/name/type/normal balance/active.
- **Journal** (`JournalEntry`, `JournalLine`): double-entry postings; lines carry debit/credit and account.
- **Income / Expense**: categorized transactions with amount/currency/date/account/reference/contact/vendor links; approval/status fields.
- **Invoices / Bills**: receivables/payables with line items, totals, due dates, balances, status.
- **Vendors**: finance vendor master (name/contact/tax/status).
- **Budgets / Tax rates / Bank accounts & transactions**: planning and reconciliation support.
- **ApprovalRequest**: maker-checker approvals for sensitive finance actions/entities.
- **FinanceAuditLog**: audit trail for finance mutations/decisions.
- **ExchangeRate**: manual FX assumption per org/base/quote/effective date.

## Controls
- **Org isolation**: all records filtered by organization.
- **RBAC**: owner/admin/accountant/approver/member/viewer rules enforced in services/APIs.
- **Maker-checker**: high-risk actions create/require approvals; approver cannot self-approve.
- **Immutability/audit**: posted/approved actions are audited; void/reversal patterns used where applicable.
- **Soft delete**: `is_deleted` on financial records where supported.
- **Money precision**: Decimal arithmetic; currency codes stored on records.

## Multi-Currency / FX
- Billing remains USD-only.
- Organization has `base_currency` (default USD) for reporting context.
- Transactions may store record currency.
- Reporting conversions use **manual ExchangeRate** only (`source=manual`).
- If an FX rate is missing, reports do not fabricate conversions: converted totals are `null` and `fx` includes missing currencies + explicit note.

## Reporting
- Financial reports/statements are generated from real DB records.
- Report metrics include finance totals, receivables/overdue, and FX assumptions.
- Composite monthly performance reports can include finance section; persisted composite reports require manager publication approval.

## APIs (selected)
- `/finance/accounts/`, `/finance/journals/`, `/finance/income/`, `/finance/expenses/`
- `/finance/invoices/`, `/finance/bills/`, `/finance/vendors/`
- `/finance/approvals/` (decision endpoints)
- `/finance/reports/*` and statements endpoints
- `/finance/exchange-rates/` (manual FX rates, owner/admin manage)
