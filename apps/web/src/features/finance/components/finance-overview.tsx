"use client";

import Link from "next/link";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Banknote,
  CreditCard,
  Plus,
  Receipt,
  Wallet,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ExchangeRatesCard } from "@/features/finance/components/exchange-rates-card";
import { useFinanceSummary, useInvoices } from "@/features/finance/hooks/use-finance";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import { ROUTES } from "@/lib/constants";

const CHART_COLORS = ["#8b5cf6", "#22d3ee", "#f59e0b", "#10b981", "#f43f5e", "#6366f1"];

function currencyOf(value: string | undefined): string {
  return value || "USD";
}

export function FinanceOverview() {
  const { data, isLoading, isError, error } = useFinanceSummary();
  const invoices = useInvoices();

  if (isError) {
    return (
      <div>
        <PageHeader title="Finance" description="Live financial position for your organization." />
        <ErrorState
          message={error instanceof Error ? error.message : "Unable to load finance data."}
        />
      </div>
    );
  }

  const currency = currencyOf(data?.currency);
  const monthly = (data?.monthly_series ?? []).map((point) => ({
    month: point.month,
    income: Number(point.income),
    expenses: Number(point.expenses),
    net: Number(point.net),
  }));
  const expenseCategories = (data?.expenses_by_category ?? []).map((row) => ({
    name: humanize(row.category),
    value: Number(row.total),
  }));
  const openInvoices = (invoices.data ?? []).filter((inv) => Number(inv.balance_due) > 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Finance"
        description="Real-time income, expenses, cash, and obligations — every figure pulled from the ledger."
        actions={
          <>
            <Button asChild variant="outline">
              <Link href={ROUTES.financeAccounting}>Open accounting</Link>
            </Button>
            <Button asChild>
              <Link href={ROUTES.approvals}>
                <Plus className="mr-2 h-4 w-4" /> Review approvals
              </Link>
            </Button>
          </>
        }
      />

      {isLoading || !data ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, index) => (
            <Skeleton key={index} className="h-28 w-full" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <KpiCard
              label="Income (period)"
              value={formatMoney(data.total_income, currency)}
              icon={ArrowUpRight}
              tone="positive"
            />
            <KpiCard
              label="Expenses (period)"
              value={formatMoney(data.total_expenses, currency)}
              icon={ArrowDownRight}
              tone="negative"
            />
            <KpiCard
              label="Net profit"
              value={formatMoney(data.net_profit, currency)}
              icon={Wallet}
              tone={Number(data.net_profit) >= 0 ? "positive" : "negative"}
            />
            <KpiCard
              label="Cash position"
              value={formatMoney(data.cash_balance, currency)}
              icon={Banknote}
              tone={Number(data.cash_balance) >= 0 ? "default" : "negative"}
              hint="Cash + bank balances"
            />
            <KpiCard
              label="Receivables"
              value={formatMoney(data.receivables, currency)}
              icon={Receipt}
              hint={`${formatMoney(data.overdue_receivables, currency)} overdue`}
              tone={Number(data.overdue_receivables) > 0 ? "warning" : "default"}
            />
            <KpiCard
              label="Payables"
              value={formatMoney(data.payables, currency)}
              icon={CreditCard}
            />
            <KpiCard
              label="Budget used"
              value={`${data.budget_utilization}%`}
              icon={Wallet}
              hint={`${formatMoney(data.budget_actual, currency)} of ${formatMoney(
                data.budget_planned,
                currency,
              )}`}
              tone={data.budget_utilization > 100 ? "negative" : "default"}
            />
            <KpiCard
              label="Pending approvals"
              value={data.counts.pending_approvals}
              icon={AlertTriangle}
              tone={data.counts.pending_approvals > 0 ? "warning" : "default"}
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="border-border bg-card rounded-xl border p-5 lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h2 className="font-display text-lg font-semibold">Cash movement</h2>
                  <p className="text-muted-foreground text-sm">Income vs expenses by month</p>
                </div>
              </div>
              {monthly.length === 0 ? (
                <EmptyState
                  title="No transactions yet"
                  description="Record income or expenses to see trends."
                />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={monthly} margin={{ left: -18, right: 8, top: 8 }}>
                      <defs>
                        <linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.35} />
                          <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="expenseFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.3} />
                          <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        className="stroke-border"
                        vertical={false}
                      />
                      <XAxis
                        dataKey="month"
                        tick={{ fontSize: 11 }}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis tick={{ fontSize: 11 }} tickLine={false} axisLine={false} />
                      <Tooltip
                        formatter={(value) => formatMoney(Number(value ?? 0), currency)}
                        contentStyle={{ borderRadius: 10, fontSize: 12 }}
                      />
                      <Area
                        type="monotone"
                        dataKey="income"
                        stroke="#8b5cf6"
                        strokeWidth={2}
                        fill="url(#incomeFill)"
                      />
                      <Area
                        type="monotone"
                        dataKey="expenses"
                        stroke="#f43f5e"
                        strokeWidth={2}
                        fill="url(#expenseFill)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="border-border bg-card rounded-xl border p-5">
              <h2 className="font-display text-lg font-semibold">Expense mix</h2>
              <p className="text-muted-foreground mb-2 text-sm">Where money is going</p>
              {expenseCategories.length === 0 ? (
                <EmptyState title="No expenses" description="Expenses appear here once recorded." />
              ) : (
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={expenseCategories}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={45}
                        outerRadius={80}
                        paddingAngle={2}
                      >
                        {expenseCategories.map((entry, index) => (
                          <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(value) => formatMoney(Number(value ?? 0), currency)} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
              <div className="mt-2 space-y-1">
                {expenseCategories.slice(0, 4).map((row, index) => (
                  <div key={row.name} className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2">
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ backgroundColor: CHART_COLORS[index % CHART_COLORS.length] }}
                      />
                      {row.name}
                    </span>
                    <span className="text-muted-foreground">
                      {formatMoney(row.value, currency)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {data.alerts.length > 0 ? (
            <div className="border-border bg-card rounded-xl border p-5">
              <h2 className="font-display mb-3 text-lg font-semibold">Attention needed</h2>
              <div className="space-y-2">
                {data.alerts.map((alert) => (
                  <div
                    key={alert.title}
                    className="border-border flex items-start gap-3 rounded-lg border p-3"
                  >
                    <AlertTriangle
                      className={
                        alert.severity === "critical" || alert.severity === "high"
                          ? "text-destructive mt-0.5 h-4 w-4 shrink-0"
                          : "mt-0.5 h-4 w-4 shrink-0 text-amber-500"
                      }
                    />
                    <div>
                      <p className="text-sm font-medium">{alert.title}</p>
                      <p className="text-muted-foreground text-sm">{alert.message}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="border-border bg-card rounded-xl border p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-lg font-semibold">Open invoices</h2>
                <Button asChild variant="ghost" size="sm">
                  <Link href={ROUTES.invoices}>View all</Link>
                </Button>
              </div>
              {openInvoices.length === 0 ? (
                <EmptyState
                  title="No open invoices"
                  description="All client invoices are settled."
                />
              ) : (
                <div className="space-y-2">
                  {openInvoices.slice(0, 5).map((invoice) => (
                    <div
                      key={invoice.id}
                      className="border-border flex items-center justify-between rounded-lg border p-3 text-sm"
                    >
                      <div>
                        <p className="font-medium">{invoice.number}</p>
                        <p className="text-muted-foreground text-xs">
                          {invoice.client_name || "Client"} · due {invoice.due_date}
                        </p>
                      </div>
                      <span className="font-medium">
                        {formatMoney(invoice.balance_due, invoice.currency)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="border-border bg-card rounded-xl border p-5">
              <h2 className="font-display mb-3 text-lg font-semibold">Quick actions</h2>
              <div className="grid gap-2 sm:grid-cols-2">
                {[
                  { label: "Record income", href: ROUTES.financeAccounting },
                  { label: "Record expense", href: ROUTES.financeAccounting },
                  { label: "New invoice", href: ROUTES.invoices },
                  { label: "New budget", href: ROUTES.budgets },
                  { label: "Vendor bills", href: ROUTES.vendors },
                  { label: "Petty cash", href: ROUTES.pettyCash },
                ].map((action) => (
                  <Button key={action.label} asChild variant="outline" className="justify-start">
                    <Link href={action.href}>{action.label}</Link>
                  </Button>
                ))}
              </div>
            </div>
          </div>

          <ExchangeRatesCard />
        </>
      )}
    </div>
  );
}
