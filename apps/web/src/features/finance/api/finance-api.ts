import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { unwrapList, withOrg } from "@/lib/api/org";
import type {
  Account,
  ApprovalRequest,
  BalanceSheet,
  BankAccount,
  BankTransaction,
  Bill,
  Budget,
  BudgetReport,
  CashFlow,
  ExpenseRecord,
  FinanceAuditLog,
  FinanceSummary,
  IncomeRecord,
  IncomeStatement,
  Invoice,
  JournalEntry,
  PettyCashAccount,
  PettyCashVoucher,
  Reconciliation,
  TrialBalanceRow,
  Vendor,
  ExchangeRate,
} from "@/features/finance/types";

function orgPath(path: string, organizationId: string): string {
  return withOrg(path, organizationId);
}

// ── Summary / statements ──────────────────────────────────────

export async function fetchFinanceSummary(orgId: string): Promise<FinanceSummary> {
  return api.get<FinanceSummary>(orgPath(API_ENDPOINTS.finance.summary, orgId));
}

export async function fetchTrialBalance(
  orgId: string,
  start?: string,
  end?: string,
): Promise<TrialBalanceRow[]> {
  const base = orgPath(API_ENDPOINTS.finance.trialBalance, orgId);
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const qs = params.toString();
  const payload = await api.get<{ rows: TrialBalanceRow[] }>(qs ? `${base}&${qs}` : base);
  return payload.rows ?? [];
}

export async function fetchIncomeStatement(
  orgId: string,
  start?: string,
  end?: string,
): Promise<IncomeStatement> {
  const base = orgPath(API_ENDPOINTS.finance.incomeStatement, orgId);
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const qs = params.toString();
  return api.get<IncomeStatement>(qs ? `${base}&${qs}` : base);
}

export async function fetchBalanceSheet(orgId: string, asOf?: string): Promise<BalanceSheet> {
  const base = orgPath(API_ENDPOINTS.finance.balanceSheet, orgId);
  return api.get<BalanceSheet>(asOf ? `${base}&as_of=${asOf}` : base);
}

export async function fetchCashFlow(
  orgId: string,
  start?: string,
  end?: string,
): Promise<CashFlow> {
  const base = orgPath(API_ENDPOINTS.finance.cashFlow, orgId);
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const qs = params.toString();
  return api.get<CashFlow>(qs ? `${base}&${qs}` : base);
}

// ── Accounts / journals ───────────────────────────────────────

export async function fetchAccounts(orgId: string): Promise<Account[]> {
  return api.get<Account[]>(orgPath(API_ENDPOINTS.finance.accounts, orgId));
}

export async function fetchJournalEntries(orgId: string): Promise<JournalEntry[]> {
  return api.get<JournalEntry[]>(orgPath(API_ENDPOINTS.finance.journalEntries, orgId));
}

export async function createJournalEntry(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<JournalEntry> {
  return api.post<JournalEntry>(API_ENDPOINTS.finance.journalEntries, {
    ...payload,
    organization_id: orgId,
  });
}

// ── Income ────────────────────────────────────────────────────

export async function fetchIncome(orgId: string): Promise<IncomeRecord[]> {
  return api.get<IncomeRecord[]>(orgPath(API_ENDPOINTS.finance.income, orgId));
}

export async function createIncome(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<IncomeRecord> {
  return api.post<IncomeRecord>(API_ENDPOINTS.finance.income, {
    ...payload,
    organization_id: orgId,
  });
}

// ── Expenses ──────────────────────────────────────────────────

export async function fetchExpenses(orgId: string): Promise<ExpenseRecord[]> {
  return api.get<ExpenseRecord[]>(orgPath(API_ENDPOINTS.finance.expenses, orgId));
}

export async function createExpense(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<ExpenseRecord> {
  return api.post<ExpenseRecord>(API_ENDPOINTS.finance.expenses, {
    ...payload,
    organization_id: orgId,
  });
}

// ── Budgets ───────────────────────────────────────────────────

export async function fetchBudgets(orgId: string): Promise<Budget[]> {
  return api.get<Budget[]>(orgPath(API_ENDPOINTS.finance.budgets, orgId));
}

export async function fetchBudgetReport(orgId: string, budgetId: string): Promise<BudgetReport> {
  return api.get<BudgetReport>(orgPath(API_ENDPOINTS.finance.budget(budgetId), orgId));
}

export async function createBudget(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<Budget> {
  return api.post<Budget>(API_ENDPOINTS.finance.budgets, {
    ...payload,
    organization_id: orgId,
  });
}

// ── Invoices ──────────────────────────────────────────────────

export async function fetchInvoices(orgId: string): Promise<Invoice[]> {
  return api.get<Invoice[]>(orgPath(API_ENDPOINTS.finance.invoices, orgId));
}

export async function createInvoice(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<Invoice> {
  return api.post<Invoice>(API_ENDPOINTS.finance.invoices, {
    ...payload,
    organization_id: orgId,
  });
}

export async function sendInvoice(orgId: string, invoiceId: string): Promise<Invoice> {
  return api.post<Invoice>(orgPath(API_ENDPOINTS.finance.invoiceSend(invoiceId), orgId), {});
}

export async function addInvoicePayment(
  orgId: string,
  invoiceId: string,
  payload: Record<string, unknown>,
): Promise<Invoice> {
  return api.post<Invoice>(
    orgPath(API_ENDPOINTS.finance.invoicePayments(invoiceId), orgId),
    payload,
  );
}

// ── Vendors & bills ──────────────────────────────────────────

export async function fetchVendors(orgId: string): Promise<Vendor[]> {
  return api.get<Vendor[]>(orgPath(API_ENDPOINTS.finance.vendors, orgId));
}

export async function createVendor(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<Vendor> {
  return api.post<Vendor>(API_ENDPOINTS.finance.vendors, {
    ...payload,
    organization_id: orgId,
  });
}

export async function fetchBills(orgId: string): Promise<Bill[]> {
  return api.get<Bill[]>(orgPath(API_ENDPOINTS.finance.bills, orgId));
}

export async function createBill(orgId: string, payload: Record<string, unknown>): Promise<Bill> {
  return api.post<Bill>(API_ENDPOINTS.finance.bills, {
    ...payload,
    organization_id: orgId,
  });
}

export async function approveBill(orgId: string, billId: string): Promise<Bill> {
  return api.post<Bill>(orgPath(API_ENDPOINTS.finance.billApprove(billId), orgId), {});
}

export async function payBill(
  orgId: string,
  billId: string,
  payload: Record<string, unknown>,
): Promise<Bill> {
  return api.post<Bill>(orgPath(API_ENDPOINTS.finance.billPayments(billId), orgId), payload);
}

// ── Petty cash ────────────────────────────────────────────────

export async function fetchPettyCash(orgId: string): Promise<PettyCashAccount[]> {
  return api.get<PettyCashAccount[]>(orgPath(API_ENDPOINTS.finance.pettyCash, orgId));
}

export async function fetchVouchers(orgId: string): Promise<PettyCashVoucher[]> {
  return api.get<PettyCashVoucher[]>(orgPath(API_ENDPOINTS.finance.vouchers, orgId));
}

export async function createPettyCash(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<PettyCashAccount> {
  return api.post<PettyCashAccount>(API_ENDPOINTS.finance.pettyCash, {
    ...payload,
    organization_id: orgId,
  });
}

export async function createVoucher(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<PettyCashVoucher> {
  return api.post<PettyCashVoucher>(API_ENDPOINTS.finance.vouchers, {
    ...payload,
    organization_id: orgId,
  });
}

export async function disburseVoucher(orgId: string, voucherId: string): Promise<PettyCashVoucher> {
  return api.post<PettyCashVoucher>(
    orgPath(API_ENDPOINTS.finance.voucherDisburse(voucherId), orgId),
    {},
  );
}

// ── Banking ───────────────────────────────────────────────────

export async function fetchBankAccounts(orgId: string): Promise<BankAccount[]> {
  return api.get<BankAccount[]>(orgPath(API_ENDPOINTS.finance.bankAccounts, orgId));
}

export async function createBankAccount(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<BankAccount> {
  return api.post<BankAccount>(API_ENDPOINTS.finance.bankAccounts, {
    ...payload,
    organization_id: orgId,
  });
}

export async function fetchBankTransactions(orgId: string): Promise<BankTransaction[]> {
  return api.get<BankTransaction[]>(orgPath(API_ENDPOINTS.finance.bankTransactions, orgId));
}

export async function fetchReconciliations(orgId: string): Promise<Reconciliation[]> {
  return api.get<Reconciliation[]>(orgPath(API_ENDPOINTS.finance.reconciliations, orgId));
}

export async function createReconciliation(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<Reconciliation> {
  return api.post<Reconciliation>(API_ENDPOINTS.finance.reconciliations, {
    ...payload,
    organization_id: orgId,
  });
}

export async function suggestMatches(
  orgId: string,
  reconciliationId: string,
): Promise<Record<string, unknown>[]> {
  const payload = await api.get<Record<string, unknown>[] | { results: Record<string, unknown>[] }>(
    orgPath(API_ENDPOINTS.finance.reconciliationSuggest(reconciliationId), orgId),
  );
  return unwrapList(payload);
}

export async function completeReconciliation(
  orgId: string,
  reconciliationId: string,
): Promise<Reconciliation> {
  return api.post<Reconciliation>(
    orgPath(API_ENDPOINTS.finance.reconciliationComplete(reconciliationId), orgId),
    {},
  );
}

// ── Approvals / audit ─────────────────────────────────────────

export async function fetchApprovals(orgId: string): Promise<ApprovalRequest[]> {
  return api.get<ApprovalRequest[]>(orgPath(API_ENDPOINTS.finance.approvals, orgId));
}

export async function decideApproval(
  orgId: string,
  approvalId: string,
  decision: "approve" | "reject",
  notes = "",
): Promise<ApprovalRequest> {
  return api.post<ApprovalRequest>(
    orgPath(API_ENDPOINTS.finance.approvalDecision(approvalId, decision), orgId),
    { notes },
  );
}

export async function fetchAuditLogs(orgId: string): Promise<FinanceAuditLog[]> {
  return api.get<FinanceAuditLog[]>(orgPath(API_ENDPOINTS.finance.auditLogs, orgId));
}

export async function fetchExchangeRates(orgId: string): Promise<ExchangeRate[]> {
  return api.get<ExchangeRate[]>(orgPath("/finance/exchange-rates/", orgId));
}

export async function createExchangeRateRequest(payload: {
  organization_id: string;
  base_currency: string;
  quote_currency: string;
  rate: string;
  effective_date: string;
  notes?: string;
}): Promise<ExchangeRate> {
  return api.post<ExchangeRate>("/finance/exchange-rates/", { ...payload, source: "manual" });
}
