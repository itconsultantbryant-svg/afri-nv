"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  addInvoicePayment,
  approveBill,
  completeReconciliation,
  createBankAccount,
  createBill,
  createBudget,
  createExpense,
  createIncome,
  createInvoice,
  createJournalEntry,
  createPettyCash,
  createReconciliation,
  createVendor,
  createVoucher,
  decideApproval,
  disburseVoucher,
  fetchAccounts,
  fetchApprovals,
  fetchAuditLogs,
  fetchBalanceSheet,
  fetchBankAccounts,
  fetchBankTransactions,
  fetchBills,
  fetchBudgetReport,
  fetchBudgets,
  fetchCashFlow,
  fetchExpenses,
  fetchFinanceSummary,
  fetchIncome,
  fetchIncomeStatement,
  fetchInvoices,
  fetchJournalEntries,
  fetchPettyCash,
  fetchReconciliations,
  fetchTrialBalance,
  fetchVendors,
  fetchVouchers,
  payBill,
  sendInvoice,
  suggestMatches,
  fetchExchangeRates,
  createExchangeRateRequest,
} from "@/features/finance/api/finance-api";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useOrganizationsStore } from "@/features/organizations/stores/organizations-store";
import { getErrorMessage } from "@/lib/api/errors";

export const financeKeys = {
  all: ["finance"] as const,
  summary: (orgId: string) => [...financeKeys.all, "summary", orgId] as const,
  accounts: (orgId: string) => [...financeKeys.all, "accounts", orgId] as const,
  journals: (orgId: string) => [...financeKeys.all, "journals", orgId] as const,
  income: (orgId: string) => [...financeKeys.all, "income", orgId] as const,
  expenses: (orgId: string) => [...financeKeys.all, "expenses", orgId] as const,
  budgets: (orgId: string) => [...financeKeys.all, "budgets", orgId] as const,
  budgetReport: (orgId: string, id: string) =>
    [...financeKeys.all, "budget-report", id, orgId] as const,
  invoices: (orgId: string) => [...financeKeys.all, "invoices", orgId] as const,
  vendors: (orgId: string) => [...financeKeys.all, "vendors", orgId] as const,
  bills: (orgId: string) => [...financeKeys.all, "bills", orgId] as const,
  pettyCash: (orgId: string) => [...financeKeys.all, "petty-cash", orgId] as const,
  vouchers: (orgId: string) => [...financeKeys.all, "vouchers", orgId] as const,
  bankAccounts: (orgId: string) => [...financeKeys.all, "bank-accounts", orgId] as const,
  bankTransactions: (orgId: string) => [...financeKeys.all, "bank-transactions", orgId] as const,
  reconciliations: (orgId: string) => [...financeKeys.all, "reconciliations", orgId] as const,
  approvals: (orgId: string) => [...financeKeys.all, "approvals", orgId] as const,
  audit: (orgId: string) => [...financeKeys.all, "audit", orgId] as const,
  trialBalance: (orgId: string, start?: string, end?: string) =>
    [...financeKeys.all, "trial", orgId, start ?? "", end ?? ""] as const,
  incomeStatement: (orgId: string, start?: string, end?: string) =>
    [...financeKeys.all, "income-statement", orgId, start ?? "", end ?? ""] as const,
  balanceSheet: (orgId: string, asOf?: string) =>
    [...financeKeys.all, "balance-sheet", orgId, asOf ?? ""] as const,
  cashFlow: (orgId: string, start?: string, end?: string) =>
    [...financeKeys.all, "cash-flow", orgId, start ?? "", end ?? ""] as const,
};

export function useActiveOrgId(): string | null {
  const storeId = useOrganizationsStore((s) => s.activeOrganizationId);
  const authOrgId = useAuthStore((s) => s.organization?.id ?? null);
  return storeId ?? authOrgId;
}

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateFinance() {
  const orgId = useOrgId();
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: financeKeys.all });
    if (orgId) {
      void queryClient.invalidateQueries({ queryKey: financeKeys.summary(orgId) });
    }
  };
}

export function useFinanceSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.summary(orgId),
    queryFn: () => fetchFinanceSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useAccounts() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.accounts(orgId),
    queryFn: () => fetchAccounts(orgId),
    enabled: Boolean(orgId),
  });
}

export function useJournalEntries() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.journals(orgId),
    queryFn: () => fetchJournalEntries(orgId),
    enabled: Boolean(orgId),
  });
}

export function useIncome() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.income(orgId),
    queryFn: () => fetchIncome(orgId),
    enabled: Boolean(orgId),
  });
}

export function useExpenses() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.expenses(orgId),
    queryFn: () => fetchExpenses(orgId),
    enabled: Boolean(orgId),
  });
}

export function useBudgets() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.budgets(orgId),
    queryFn: () => fetchBudgets(orgId),
    enabled: Boolean(orgId),
  });
}

export function useBudgetReport(id: string | null) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.budgetReport(orgId, id ?? ""),
    queryFn: () => fetchBudgetReport(orgId, id as string),
    enabled: Boolean(orgId && id),
  });
}

export function useInvoices() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.invoices(orgId),
    queryFn: () => fetchInvoices(orgId),
    enabled: Boolean(orgId),
  });
}

export function useVendors() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.vendors(orgId),
    queryFn: () => fetchVendors(orgId),
    enabled: Boolean(orgId),
  });
}

export function useBills() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.bills(orgId),
    queryFn: () => fetchBills(orgId),
    enabled: Boolean(orgId),
  });
}

export function usePettyCash() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.pettyCash(orgId),
    queryFn: () => fetchPettyCash(orgId),
    enabled: Boolean(orgId),
  });
}

export function useVouchers() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.vouchers(orgId),
    queryFn: () => fetchVouchers(orgId),
    enabled: Boolean(orgId),
  });
}

export function useBankAccounts() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.bankAccounts(orgId),
    queryFn: () => fetchBankAccounts(orgId),
    enabled: Boolean(orgId),
  });
}

export function useBankTransactions() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.bankTransactions(orgId),
    queryFn: () => fetchBankTransactions(orgId),
    enabled: Boolean(orgId),
  });
}

export function useReconciliations() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.reconciliations(orgId),
    queryFn: () => fetchReconciliations(orgId),
    enabled: Boolean(orgId),
  });
}

export function useApprovals() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.approvals(orgId),
    queryFn: () => fetchApprovals(orgId),
    enabled: Boolean(orgId),
  });
}

export function useAuditLogs() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.audit(orgId),
    queryFn: () => fetchAuditLogs(orgId),
    enabled: Boolean(orgId),
  });
}

export function useTrialBalance(start?: string, end?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.trialBalance(orgId, start, end),
    queryFn: () => fetchTrialBalance(orgId, start, end),
    enabled: Boolean(orgId),
  });
}

export function useIncomeStatementData(start?: string, end?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.incomeStatement(orgId, start, end),
    queryFn: () => fetchIncomeStatement(orgId, start, end),
    enabled: Boolean(orgId),
  });
}

export function useBalanceSheet(asOf?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.balanceSheet(orgId, asOf),
    queryFn: () => fetchBalanceSheet(orgId, asOf),
    enabled: Boolean(orgId),
  });
}

export function useCashFlow(start?: string, end?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: financeKeys.cashFlow(orgId, start, end),
    queryFn: () => fetchCashFlow(orgId, start, end),
    enabled: Boolean(orgId),
  });
}

// ── Mutations ─────────────────────────────────────────────────

function useFinanceMutation<TInput, TResult>(
  mutationFn: (input: TInput) => Promise<TResult>,
  message: string,
) {
  const invalidate = useInvalidateFinance();
  return useMutation({
    mutationFn,
    onSuccess: () => {
      toast.success(message);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateIncome() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createIncome(orgId, payload),
    "Income recorded",
  );
}

export function useCreateExpense() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createExpense(orgId, payload),
    "Expense submitted",
  );
}

export function useCreateBudget() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createBudget(orgId, payload),
    "Budget created",
  );
}

export function useCreateInvoice() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createInvoice(orgId, payload),
    "Invoice created",
  );
}

export function useSendInvoice() {
  const orgId = useOrgId();
  return useFinanceMutation((invoiceId: string) => sendInvoice(orgId, invoiceId), "Invoice sent");
}

export function useAddInvoicePayment() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (input: { invoiceId: string; payload: Record<string, unknown> }) =>
      addInvoicePayment(orgId, input.invoiceId, input.payload),
    "Payment recorded",
  );
}

export function useCreateVendor() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createVendor(orgId, payload),
    "Vendor added",
  );
}

export function useCreateBill() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createBill(orgId, payload),
    "Vendor bill created",
  );
}

export function useApproveBill() {
  const orgId = useOrgId();
  return useFinanceMutation((billId: string) => approveBill(orgId, billId), "Bill approved");
}

export function usePayBill() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (input: { billId: string; payload: Record<string, unknown> }) =>
      payBill(orgId, input.billId, input.payload),
    "Bill payment recorded",
  );
}

export function useCreatePettyCash() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createPettyCash(orgId, payload),
    "Petty cash account created",
  );
}

export function useCreateVoucher() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createVoucher(orgId, payload),
    "Voucher submitted",
  );
}

export function useDisburseVoucher() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (voucherId: string) => disburseVoucher(orgId, voucherId),
    "Voucher disbursed",
  );
}

export function useCreateBankAccount() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createBankAccount(orgId, payload),
    "Bank account created",
  );
}

export function useCreateReconciliation() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createReconciliation(orgId, payload),
    "Reconciliation started",
  );
}

export function useCompleteReconciliation() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (id: string) => completeReconciliation(orgId, id),
    "Reconciliation completed",
  );
}

export function useSuggestMatches() {
  const orgId = useOrgId();
  return useMutation({
    mutationFn: (reconciliationId: string) => suggestMatches(orgId, reconciliationId),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDecision() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (input: { id: string; decision: "approve" | "reject"; notes?: string }) =>
      decideApproval(orgId, input.id, input.decision, input.notes),
    "Decision recorded",
  );
}

export function useCreateJournalEntry() {
  const orgId = useOrgId();
  return useFinanceMutation(
    (payload: Record<string, unknown>) => createJournalEntry(orgId, payload),
    "Journal entry posted",
  );
}

export function useExchangeRates() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: ["finance", "exchange-rates", orgId],
    enabled: Boolean(orgId),
    queryFn: () => fetchExchangeRates(orgId),
  });
}

export function useCreateExchangeRate() {
  const queryClient = useQueryClient();
  const orgId = useOrgId();
  return useMutation({
    mutationFn: (payload: {
      base_currency: string;
      quote_currency: string;
      rate: string;
      effective_date: string;
      notes?: string;
    }) => createExchangeRateRequest({ organization_id: orgId, ...payload }),
    onSuccess: () => {
      toast.success("Exchange rate saved");
      void queryClient.invalidateQueries({ queryKey: ["finance", "exchange-rates", orgId] });
    },
    onError: () => {
      toast.error("Could not save exchange rate.");
    },
  });
}
