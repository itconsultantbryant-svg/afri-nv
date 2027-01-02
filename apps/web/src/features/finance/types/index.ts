export type Money = string;

export type FinanceAlert = {
  severity: "low" | "moderate" | "high" | "critical" | string;
  title: string;
  message: string;
};

export type FinanceSummary = {
  period: { start: string; end: string };
  currency: string;
  total_income: Money;
  total_expenses: Money;
  net_profit: Money;
  gross_profit: Money;
  cash_balance: Money;
  receivables: Money;
  payables: Money;
  overdue_receivables: Money;
  budget_planned: Money;
  budget_actual: Money;
  budget_utilization: number;
  monthly_series: { month: string; income: Money; expenses: Money; net: Money }[];
  income_by_category: { category: string; total: Money }[];
  expenses_by_category: { category: string; total: Money }[];
  alerts: FinanceAlert[];
  counts: {
    income_records: number;
    expense_records: number;
    pending_approvals: number;
    unmatched_bank_transactions: number;
  };
};

export type Account = {
  id: string;
  code: string;
  name: string;
  type: "asset" | "liability" | "equity" | "revenue" | "expense";
  subtype?: string;
  is_cash: boolean;
  is_active: boolean;
  normal_balance?: string;
};

export type JournalLine = {
  id: string;
  account: string;
  account_code?: string;
  account_name?: string;
  account_type?: string;
  description: string;
  debit: Money;
  credit: Money;
  department?: string;
  project?: string;
};

export type JournalEntry = {
  id: string;
  entry_no: string;
  date: string;
  memo: string;
  reference: string;
  status: "draft" | "posted" | "reversed";
  source_type: string;
  lines: JournalLine[];
  total_debit?: Money;
  total_credit?: Money;
  created_at: string;
};

export type IncomeRecord = {
  id: string;
  reference: string;
  category: string;
  client_name?: string;
  payer_name?: string;
  description: string;
  amount: Money;
  currency: string;
  payment_method: string;
  received_on: string;
  status: string;
  account_name?: string;
};

export type ExpenseRecord = {
  id: string;
  reference: string;
  category: string;
  description: string;
  amount: Money;
  currency: string;
  payment_method: string;
  paid_on: string;
  status: string;
  vendor_name?: string;
  recipient?: string;
  account_name?: string;
};

export type BudgetLine = {
  id: string;
  label: string;
  category: string;
  account_id: string | null;
  account_name?: string;
  planned_amount?: Money;
  planned?: Money;
  actual?: Money;
  remaining?: Money;
  utilization?: number;
  notes?: string;
};

export type Budget = {
  id: string;
  name: string;
  fiscal_year: number;
  start_date: string;
  end_date: string;
  scope: string;
  department: string;
  project: string;
  currency: string;
  status: string;
  total_planned: Money;
  lines: BudgetLine[];
};

export type BudgetReport = {
  id: string;
  name: string;
  status: string;
  currency: string;
  start_date: string;
  end_date: string;
  total_planned: Money;
  total_actual: Money;
  remaining: Money;
  utilization: number;
  lines: BudgetLine[];
};

export type InvoiceItem = {
  id: string;
  description: string;
  quantity: string;
  unit_price: Money;
  tax_rate: string;
  line_total: Money;
};

export type InvoicePayment = {
  id: string;
  amount: Money;
  currency: string;
  method: string;
  reference: string;
  received_on: string;
  account_name?: string;
};

export type Invoice = {
  id: string;
  number: string;
  contact_name?: string;
  client_name?: string;
  issue_date: string;
  due_date: string;
  currency: string;
  subtotal: Money;
  tax_amount: Money;
  total: Money;
  amount_paid: Money;
  balance_due: Money;
  status: string;
  items: InvoiceItem[];
  payments?: InvoicePayment[];
  notes?: string;
};

export type Vendor = {
  id: string;
  name: string;
  email: string;
  phone: string;
  address: string;
  tax_id: string;
  status: string;
  notes?: string;
};

export type Bill = {
  id: string;
  number: string;
  vendor: string;
  vendor_name?: string;
  issue_date: string;
  due_date: string;
  currency: string;
  subtotal: Money;
  tax_amount: Money;
  total: Money;
  amount_paid: Money;
  balance_due: Money;
  status: string;
  notes?: string;
};

export type PettyCashAccount = {
  id: string;
  name: string;
  custodian_name: string;
  float_amount: Money;
  balance: Money;
  currency: string;
  status: string;
  vouchers?: PettyCashVoucher[];
};

export type PettyCashVoucher = {
  id: string;
  account: string;
  voucher_no: string;
  payee: string;
  purpose: string;
  amount: Money;
  issued_on: string;
  status: string;
};

export type BankAccount = {
  id: string;
  name: string;
  bank_name: string;
  account_number: string;
  currency: string;
  opening_balance: Money;
  current_balance: Money;
  is_active: boolean;
};

export type BankTransaction = {
  id: string;
  bank_account: string;
  date: string;
  description: string;
  amount: Money;
  reference: string;
  status: "unmatched" | "matched" | "ignored";
};

export type Reconciliation = {
  id: string;
  bank_account: string;
  start_date: string;
  end_date: string;
  statement_balance: Money;
  book_balance: Money;
  status: "open" | "completed";
  notes?: string;
};

export type ApprovalRequest = {
  id: string;
  entity_type: string;
  entity_id: string;
  action: string;
  title: string;
  description: string;
  amount: Money;
  currency: string;
  status: "pending" | "approved" | "rejected" | "cancelled";
  requested_by?: string | null;
  created_at: string;
};

export type FinanceAuditLog = {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  actor_email?: string;
  created_at: string;
};

export type TrialBalanceRow = {
  code: string;
  name: string;
  type: string;
  debit: Money;
  credit: Money;
  balance: Money;
};

export type StatementSection = {
  code: string;
  name: string;
  amount?: Money;
  debit?: Money;
  credit?: Money;
  balance?: Money;
};

export type IncomeStatement = {
  revenue: TrialBalanceRow[];
  expenses: TrialBalanceRow[];
  total_revenue: Money;
  total_expenses: Money;
  net_profit: Money;
  period: { start: string; end: string };
};

export type BalanceSheet = {
  as_of: string;
  assets: StatementSection[];
  liabilities: StatementSection[];
  equity: StatementSection[];
  total_assets: Money;
  total_liabilities: Money;
  total_equity: Money;
  balanced: boolean;
};

export type CashFlow = {
  period: { start: string; end: string };
  inflows: Money;
  outflows: Money;
  net: Money;
  by_source: { source: string; inflow: Money; outflow: Money; net: Money }[];
};

export const INCOME_CATEGORIES = [
  "client_payment",
  "product_sales",
  "service_revenue",
  "subscription_revenue",
  "contract_payment",
  "project_payment",
  "grant_donation",
  "investment_income",
  "interest_income",
  "other_income",
] as const;

export const EXPENSE_CATEGORIES = [
  "salaries",
  "rent",
  "utilities",
  "internet",
  "transportation",
  "fuel",
  "marketing",
  "software",
  "equipment",
  "office_supplies",
  "travel",
  "professional_services",
  "maintenance",
  "taxes",
  "project",
  "operational",
  "miscellaneous",
] as const;

export const PAYMENT_METHODS = [
  "cash",
  "bank_transfer",
  "card",
  "mobile_money",
  "cheque",
  "other",
] as const;

export function humanize(value: string): string {
  return value.replace(/[_-]+/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

export type ExchangeRate = {
  id: string;
  organization_id: string;
  base_currency: string;
  quote_currency: string;
  rate: string;
  effective_date: string;
  source: string;
  notes?: string;
};
