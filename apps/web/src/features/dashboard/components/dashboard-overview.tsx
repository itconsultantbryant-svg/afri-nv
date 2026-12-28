"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  ArrowDownRight,
  Bot,
  Building2,
  FolderKanban,
  Landmark,
  Loader2,
  Package,
  Play,
  Plug,
  Radar,
  Receipt,
  Scale,
  Send,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
  UserCog,
  Wallet,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useDashboardStats } from "@/features/dashboard/hooks/use-dashboard";
import { useFinanceSummary, useInvoices } from "@/features/finance/hooks/use-finance";
import { useApprovals } from "@/features/finance/hooks/use-finance";
import {
  useDecideTask,
  useGoals,
  usePerformance,
  useSendCommand,
  useTasks,
} from "@/features/agents/hooks/use-agent-workspace";
import type { CommandResult } from "@/features/agents/types/workspace";
import { ROUTES } from "@/lib/constants";
import { cn } from "@/lib/utils/cn";

function money(value: string | number | null | undefined, currency = "USD"): string {
  const amount = typeof value === "number" ? value : Number(value ?? 0);
  if (Number.isNaN(amount)) return "—";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency || "USD",
    maximumFractionDigits: 0,
  }).format(amount);
}

function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-white/10 bg-white/[0.03] p-5 backdrop-blur",
        className,
      )}
    >
      {children}
    </div>
  );
}

function KpiTile({
  label,
  value,
  hint,
  icon: Icon,
  tone = "default",
}: {
  label: string;
  value: string;
  hint?: string;
  icon: React.ComponentType<{ className?: string }>;
  tone?: "default" | "positive" | "negative" | "warning";
}) {
  const toneClass =
    tone === "positive"
      ? "text-emerald-400"
      : tone === "negative"
        ? "text-rose-400"
        : tone === "warning"
          ? "text-amber-300"
          : "text-white";
  return (
    <Card className="relative overflow-hidden">
      <div className="pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full bg-violet-500/10 blur-2xl" />
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
        <Icon className="h-4 w-4 text-violet-300" />
      </div>
      <p className={cn("font-display mt-3 text-2xl font-semibold tracking-tight", toneClass)}>
        {value}
      </p>
      {hint ? <p className="mt-1 text-xs text-slate-500">{hint}</p> : null}
    </Card>
  );
}

export function DashboardOverview() {
  const user = useAuthStore((state) => state.user);
  const stats = useDashboardStats();
  const summary = useFinanceSummary();
  const invoices = useInvoices();
  const approvals = useApprovals();
  const tasks = useTasks();
  const goals = useGoals();
  const performance = usePerformance();
  const sendCommand = useSendCommand();
  const decideTask = useDecideTask();

  const [prompt, setPrompt] = useState("");
  const [turns, setTurns] = useState<{ id: string; prompt: string; result: CommandResult }[]>([]);

  const currency = summary.data?.currency ?? "USD";
  const monthly = useMemo(
    () =>
      (summary.data?.monthly_series ?? []).map((point) => ({
        month: point.month,
        income: Number(point.income),
        expenses: Number(point.expenses),
      })),
    [summary.data],
  );
  const openInvoices = (invoices.data ?? []).filter((inv) => Number(inv.balance_due) > 0);
  const pendingApprovals = (approvals.data ?? []).filter((a) => a.status === "pending");
  const awaitingTasks = (tasks.data ?? []).filter((t) => t.status === "awaiting_approval");
  const activeGoals = (goals.data ?? []).slice(0, 4);
  const totals = performance.data?.totals;

  const greeting = user?.fullName ? `Welcome back, ${user.fullName.split(" ")[0]}` : "Welcome back";

  function submitCommand(message?: string) {
    const text = (message ?? prompt).trim();
    if (!text) return;
    const id = `${Date.now()}`;
    setPrompt("");
    sendCommand.mutate(
      { message: text },
      {
        onSuccess: (result) => {
          setTurns((prev) => [{ id, prompt: text, result }, ...prev]);
        },
      },
    );
  }

  return (
    <div className="-mx-4 -mt-6 min-h-[calc(100vh-4rem)] bg-[#070b14] px-4 py-6 text-slate-100 md:-mx-6 md:-mt-8 md:px-6 md:py-8">
      <div className="pointer-events-none fixed inset-x-0 top-0 -z-0 h-72 bg-[radial-gradient(ellipse_at_top,rgba(124,58,237,0.18),transparent_60%)]" />

      <div className="relative mx-auto max-w-[1500px] space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-violet-300">
              NovaPulse · AI Business OS
            </p>
            <h1 className="font-display mt-1 text-3xl font-semibold tracking-tight text-white">
              {greeting}
            </h1>
            <p className="mt-1 text-sm text-slate-400">
              Live financials, AI workforce, and priorities — all in one command surface.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href={ROUTES.commandCenter}
              className="inline-flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-violet-500"
            >
              <Radar className="h-4 w-4" /> Open command center
            </Link>
            <Link
              href={ROUTES.finance}
              className="inline-flex items-center gap-2 rounded-lg border border-white/15 px-4 py-2 text-sm font-medium text-slate-200 transition hover:bg-white/5"
            >
              <Wallet className="h-4 w-4" /> Finance
            </Link>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {[
            { href: ROUTES.operations, label: "Business Operations", icon: Building2 },
            { href: ROUTES.hr, label: "Human Resources", icon: UserCog },
            { href: ROUTES.projects, label: "Projects & Tasks", icon: FolderKanban },
            { href: ROUTES.procurement, label: "Procurement", icon: Package },
            { href: ROUTES.compliance, label: "Compliance & Risk", icon: Scale },
            { href: ROUTES.integrations, label: "Integrations", icon: Plug },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm font-medium text-slate-200 transition hover:border-violet-400/40 hover:bg-violet-500/10"
              >
                <Icon className="h-4 w-4 text-violet-300" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </div>

        <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
          {/* Main column */}
          <div className="min-w-0 space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <KpiTile
                label="Net profit"
                value={money(summary.data?.net_profit, currency)}
                icon={Wallet}
                tone={Number(summary.data?.net_profit ?? 0) >= 0 ? "positive" : "negative"}
                hint="This period"
              />
              <KpiTile
                label="Cash position"
                value={money(summary.data?.cash_balance, currency)}
                icon={Landmark}
                hint="Cash + bank"
              />
              <KpiTile
                label="Receivables"
                value={money(summary.data?.receivables, currency)}
                icon={Receipt}
                tone={Number(summary.data?.overdue_receivables ?? 0) > 0 ? "warning" : "default"}
                hint={`${money(summary.data?.overdue_receivables, currency)} overdue`}
              />
              <KpiTile
                label="Payables"
                value={money(summary.data?.payables, currency)}
                icon={ArrowDownRight}
                hint={`${summary.data?.counts.pending_approvals ?? 0} pending approvals`}
              />
            </div>

            <Card>
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-display text-lg font-semibold text-white">Cash flow</h2>
                  <p className="text-sm text-slate-400">Income vs expenses by month</p>
                </div>
                <div className="flex items-center gap-4 text-xs">
                  <span className="flex items-center gap-1.5 text-slate-300">
                    <span className="h-2 w-2 rounded-full bg-violet-400" /> Income
                  </span>
                  <span className="flex items-center gap-1.5 text-slate-300">
                    <span className="h-2 w-2 rounded-full bg-rose-400" /> Expenses
                  </span>
                </div>
              </div>
              {summary.isLoading ? (
                <div className="h-64 animate-pulse rounded-lg bg-white/5" />
              ) : monthly.length === 0 ? (
                <div className="flex h-64 flex-col items-center justify-center gap-2 text-center text-sm text-slate-500">
                  <TrendingUp className="h-7 w-7" />
                  No transactions yet. Record income or expenses to see trends.
                </div>
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={monthly} margin={{ left: -18, right: 8, top: 8 }}>
                      <defs>
                        <linearGradient id="dashIncome" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#a78bfa" stopOpacity={0.45} />
                          <stop offset="95%" stopColor="#a78bfa" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="dashExpense" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#fb7185" stopOpacity={0.35} />
                          <stop offset="95%" stopColor="#fb7185" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="rgba(255,255,255,0.06)"
                        vertical={false}
                      />
                      <XAxis
                        dataKey="month"
                        tick={{ fontSize: 11, fill: "#94a3b8" }}
                        tickLine={false}
                        axisLine={false}
                      />
                      <YAxis
                        tick={{ fontSize: 11, fill: "#94a3b8" }}
                        tickLine={false}
                        axisLine={false}
                      />
                      <Tooltip
                        formatter={(value) => money(Number(value ?? 0), currency)}
                        contentStyle={{
                          borderRadius: 10,
                          fontSize: 12,
                          background: "#0f172a",
                          border: "1px solid rgba(255,255,255,0.1)",
                          color: "#e2e8f0",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="income"
                        stroke="#a78bfa"
                        strokeWidth={2}
                        fill="url(#dashIncome)"
                      />
                      <Area
                        type="monotone"
                        dataKey="expenses"
                        stroke="#fb7185"
                        strokeWidth={2}
                        fill="url(#dashExpense)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            <div className="grid gap-4 lg:grid-cols-2">
              <Card>
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-display text-lg font-semibold text-white">Open invoices</h2>
                  <Link
                    href={ROUTES.invoices}
                    className="text-xs text-violet-300 hover:text-violet-200"
                  >
                    View all
                  </Link>
                </div>
                {openInvoices.length === 0 ? (
                  <p className="py-6 text-center text-sm text-slate-500">
                    All invoices are settled.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {openInvoices.slice(0, 4).map((invoice) => (
                      <div
                        key={invoice.id}
                        className="flex items-center justify-between rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm"
                      >
                        <div>
                          <p className="font-medium text-slate-100">{invoice.number}</p>
                          <p className="text-xs text-slate-400">
                            {invoice.contact_name || invoice.client_name || "Client"} · due{" "}
                            {invoice.due_date}
                          </p>
                        </div>
                        <span className="font-medium text-slate-100">
                          {money(invoice.balance_due, invoice.currency)}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </Card>

              <Card>
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="font-display flex items-center gap-2 text-lg font-semibold text-white">
                    <ShieldCheck className="h-4 w-4 text-amber-300" /> Approvals
                  </h2>
                  <Link
                    href={ROUTES.approvals}
                    className="text-xs text-violet-300 hover:text-violet-200"
                  >
                    Open queue
                  </Link>
                </div>
                {pendingApprovals.length === 0 && awaitingTasks.length === 0 ? (
                  <p className="py-6 text-center text-sm text-slate-500">You are all caught up.</p>
                ) : (
                  <div className="space-y-2">
                    {pendingApprovals.slice(0, 3).map((approval) => (
                      <div
                        key={approval.id}
                        className="flex items-center justify-between rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm"
                      >
                        <div>
                          <p className="font-medium text-slate-100">{approval.title}</p>
                          <p className="text-xs text-slate-400">
                            {approval.entity_type} · {money(approval.amount, approval.currency)}
                          </p>
                        </div>
                        <Link
                          href={ROUTES.approvals}
                          className="text-xs text-violet-300 hover:text-violet-200"
                        >
                          Review
                        </Link>
                      </div>
                    ))}
                    {awaitingTasks.slice(0, 2).map((task) => (
                      <div
                        key={task.id}
                        className="flex items-center justify-between rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm"
                      >
                        <div>
                          <p className="font-medium text-slate-100">{task.title}</p>
                          <p className="text-xs text-slate-400">{task.agent?.name ?? "AI task"}</p>
                        </div>
                        <div className="flex gap-1">
                          <button
                            type="button"
                            onClick={() =>
                              decideTask.mutate({ taskId: task.id, decision: "approve" })
                            }
                            className="rounded bg-emerald-500/20 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-500/30"
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              decideTask.mutate({ taskId: task.id, decision: "reject" })
                            }
                            className="rounded bg-white/10 px-2 py-1 text-xs text-slate-300 hover:bg-white/15"
                          >
                            Reject
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          </div>

          {/* AI rail */}
          <div className="space-y-6">
            <Card className="relative overflow-hidden">
              <div className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-violet-600/20 blur-3xl" />
              <div className="mb-3 flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-violet-600/20 text-violet-300">
                  <Sparkles className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-white">AI Chief of Staff</p>
                  <p className="text-xs text-slate-400">Routes work to your AI team</p>
                </div>
              </div>

              <div className="mb-3 max-h-64 space-y-2 overflow-y-auto">
                {turns.length === 0 && !sendCommand.isPending ? (
                  <p className="rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm text-slate-400">
                    Ask about finances, tasks, or goals. Sensitive actions are prepared for your
                    approval — never executed silently.
                  </p>
                ) : null}
                {sendCommand.isPending ? (
                  <div className="flex items-center gap-2 text-sm text-slate-400">
                    <Loader2 className="h-4 w-4 animate-spin" /> Thinking…
                  </div>
                ) : null}
                {turns.map((turn) => (
                  <div key={turn.id} className="space-y-1">
                    <p className="text-right text-xs text-slate-400">{turn.prompt}</p>
                    <div className="rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm text-slate-200">
                      <p className="mb-1 text-[11px] text-violet-300">
                        {turn.result.agent?.name ?? "AI Operations"}
                      </p>
                      <p className="whitespace-pre-wrap">{turn.result.answer}</p>
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex items-end gap-2">
                <input
                  value={prompt}
                  onChange={(event) => setPrompt(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      event.preventDefault();
                      submitCommand();
                    }
                  }}
                  placeholder="Ask your AI team…"
                  className="h-9 w-full rounded-lg border border-white/10 bg-[#0b1120] px-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => submitCommand()}
                  disabled={!prompt.trim() || sendCommand.isPending}
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-violet-600 text-white transition hover:bg-violet-500 disabled:opacity-40"
                >
                  <Send className="h-4 w-4" />
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {["Review finances", "Show overdue invoices", "Prepare a budget"].map(
                  (suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => submitCommand(suggestion)}
                      className="rounded-full border border-white/10 px-2.5 py-1 text-[11px] text-slate-300 transition hover:bg-white/5"
                    >
                      {suggestion}
                    </button>
                  ),
                )}
              </div>
            </Card>

            <Card>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display flex items-center gap-2 text-sm font-semibold text-white">
                  <Target className="h-4 w-4 text-violet-300" /> Goals
                </h2>
                <Link href={ROUTES.goals} className="text-xs text-violet-300 hover:text-violet-200">
                  All
                </Link>
              </div>
              {goals.isLoading ? (
                <div className="h-20 animate-pulse rounded-lg bg-white/5" />
              ) : activeGoals.length === 0 ? (
                <p className="text-sm text-slate-500">No goals yet.</p>
              ) : (
                <div className="space-y-3">
                  {activeGoals.map((goal) => (
                    <div key={goal.id}>
                      <div className="flex items-center justify-between text-xs">
                        <span className="truncate text-slate-300">{goal.title}</span>
                        <span className="text-slate-500">{goal.progress}%</span>
                      </div>
                      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-400"
                          style={{ width: `${Math.min(Math.max(goal.progress, 0), 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display flex items-center gap-2 text-sm font-semibold text-white">
                  <Bot className="h-4 w-4 text-violet-300" /> AI workforce
                </h2>
                <Link
                  href={ROUTES.aiEmployees}
                  className="text-xs text-violet-300 hover:text-violet-200"
                >
                  Team
                </Link>
              </div>
              <div className="grid grid-cols-2 gap-3 text-center">
                <div className="rounded-lg border border-white/5 bg-white/[0.02] p-3">
                  <p className="text-xl font-semibold text-white">{totals?.employees ?? 0}</p>
                  <p className="text-[11px] text-slate-400">Employees</p>
                </div>
                <div className="rounded-lg border border-white/5 bg-white/[0.02] p-3">
                  <p className="text-xl font-semibold text-white">
                    {totals?.completion_rate ?? 0}%
                  </p>
                  <p className="text-[11px] text-slate-400">Completion</p>
                </div>
                <div className="rounded-lg border border-white/5 bg-white/[0.02] p-3">
                  <p className="text-xl font-semibold text-white">{totals?.pending ?? 0}</p>
                  <p className="text-[11px] text-slate-400">Pending tasks</p>
                </div>
                <div className="rounded-lg border border-white/5 bg-white/[0.02] p-3">
                  <p className="text-xl font-semibold text-white">
                    {totals?.awaiting_approval ?? 0}
                  </p>
                  <p className="text-[11px] text-slate-400">Need approval</p>
                </div>
              </div>
              <div className="mt-3 flex items-center justify-between rounded-lg border border-white/5 bg-white/[0.02] p-3 text-sm">
                <span className="flex items-center gap-2 text-slate-300">
                  <Play className="h-4 w-4 text-violet-300" /> Workflows active
                </span>
                <span className="font-medium text-white">{stats.data?.workflowsActive ?? 0}</span>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
