"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { TrendingUp } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { PageHeader } from "@/components/shared/page-header";
import { useAnalyticsOverview } from "@/features/analytics/hooks/use-analytics";
import { formatNumber } from "@/lib/utils/format";

function money(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function percent(value: number | null) {
  return value === null ? "—" : `${value.toFixed(1)}%`;
}

type Card = {
  label: string;
  value: string;
  hint?: string;
};

function KpiCard({ card }: { card: Card }) {
  return (
    <div className="border-border bg-card rounded-xl border p-4">
      <p className="text-muted-foreground text-xs uppercase tracking-wide">{card.label}</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums">{card.value}</p>
      {card.hint ? <p className="text-muted-foreground mt-1 text-xs">{card.hint}</p> : null}
    </div>
  );
}

export function AnalyticsDashboard() {
  const { data, isLoading, isError, refetch } = useAnalyticsOverview();
  const kpis = data?.kpis;
  const series = data?.series ?? [];
  const availability = data?.availability;
  const reasons = data?.reasons;

  const cards: Card[] = [
    {
      label: "Paid revenue",
      value: kpis ? money(kpis.paidRevenue) : "—",
      hint: kpis
        ? availability?.revenue
          ? `${kpis.paidInvoiceCount} paid invoice${kpis.paidInvoiceCount === 1 ? "" : "s"}`
          : reasons?.revenue
        : undefined,
    },
    {
      label: "MRR",
      value: kpis ? money(kpis.mrr) : "—",
      hint: kpis && kpis.mrr === 0 ? "No active subscriptions yet" : undefined,
    },
    {
      label: "ARR",
      value: kpis ? money(kpis.arr) : "—",
      hint: kpis && kpis.arr === 0 ? "No active subscriptions yet" : undefined,
    },
    {
      label: "Churn",
      value: kpis ? percent(kpis.churn) : "—",
      hint: kpis && kpis.churn === null ? reasons?.churn : "Share of cancelled subscriptions",
    },
    {
      label: "Retention",
      value: kpis ? percent(kpis.retention) : "—",
      hint: kpis && kpis.retention === null ? reasons?.retention : "Share of active subscriptions",
    },
    {
      label: "AI usage",
      value: kpis ? `${formatNumber(kpis.aiUsage)} tokens` : "—",
      hint: kpis && !availability?.aiUsage ? reasons?.aiUsage : "Recorded AI tokens",
    },
    {
      label: "CSAT",
      value: kpis && kpis.csat !== null ? kpis.csat.toFixed(2) : "—",
      hint: kpis && kpis.csat === null ? reasons?.csat : "Average of rated client feedback",
    },
    {
      label: "Automation success",
      value: kpis ? percent(kpis.automationSuccessRate) : "—",
      hint:
        kpis && kpis.automationSuccessRate === null
          ? reasons?.automation
          : kpis
            ? `${kpis.automationRuns} workflow run${kpis.automationRuns === 1 ? "" : "s"}`
            : undefined,
    },
  ];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Analytics"
        description="Live revenue, retention, satisfaction, automation, and AI usage from your workspace records."
      />

      {isLoading ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-24 rounded-xl" />
          ))}
        </div>
      ) : null}

      {isError ? (
        <EmptyState
          icon={TrendingUp}
          title="Couldn’t load analytics"
          description="Check your connection and try again."
          actionLabel="Retry"
          onAction={() => void refetch()}
        />
      ) : null}

      {!isLoading && !isError && kpis && availability ? (
        <>
          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {cards.map((card) => (
              <KpiCard key={card.label} card={card} />
            ))}
          </section>

          <div className="grid gap-4 lg:grid-cols-2">
            <section className="border-border bg-card rounded-xl border p-4">
              <div className="mb-4 flex items-center justify-between gap-2">
                <h2 className="font-medium">Paid invoice revenue</h2>
                <span className="text-muted-foreground text-xs">Last 12 months</span>
              </div>
              {!availability.revenue ? (
                <EmptyState
                  icon={TrendingUp}
                  title="No paid revenue yet"
                  description={
                    reasons?.revenue ??
                    "Paid invoices recorded for your workspace will appear here by month."
                  }
                />
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={series}>
                      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                      <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="revenue"
                        stroke="#0d9488"
                        fill="#0d948833"
                        name="Paid revenue"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>

            <section className="border-border bg-card rounded-xl border p-4">
              <div className="mb-4 flex items-center justify-between gap-2">
                <h2 className="font-medium">AI usage</h2>
                <span className="text-muted-foreground text-xs">Tokens recorded</span>
              </div>
              {!availability.aiUsage ? (
                <EmptyState
                  icon={TrendingUp}
                  title="No AI usage yet"
                  description={
                    reasons?.aiUsage ??
                    "AI tokens consumed by your agents and tools will appear here."
                  }
                />
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={series}>
                      <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                      <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                      <YAxis tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="aiUsage"
                        stroke="#0f766e"
                        strokeWidth={2}
                        dot={false}
                        name="AI tokens"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
          </div>

          {reasons?.latency ? (
            <p className="text-muted-foreground text-xs">{reasons.latency}</p>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
