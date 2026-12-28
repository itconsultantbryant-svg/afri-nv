import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import { isDemoMode } from "@/lib/constants";
import type {
  AnalyticsAvailability,
  AnalyticsKpis,
  AnalyticsOverview,
  AnalyticsReasons,
  TimeseriesPoint,
} from "@/features/analytics/types";

function demoOverview(): AnalyticsOverview {
  const series: TimeseriesPoint[] = Array.from({ length: 12 }).map((_, i) => {
    const d = new Date();
    d.setMonth(d.getMonth() - (11 - i));
    return {
      date: d.toISOString().slice(0, 7),
      revenue: 320000 + i * 18000 + (i % 3) * 4000,
      aiUsage: 28000 + i * 2500,
    };
  });
  const last = series[series.length - 1];
  return {
    kpis: {
      mrr: 118000,
      arr: 118000 * 12,
      paidRevenue: last.revenue,
      paidInvoiceCount: 12,
      aiUsage: last.aiUsage,
      churn: 1.2,
      retention: 98.8,
      csat: 4.6,
      automationSuccessRate: 96,
      automationRuns: 25,
    },
    series,
    availability: {
      revenue: true,
      churn: true,
      retention: true,
      aiUsage: true,
      csat: true,
      automation: true,
    },
    reasons: {},
  };
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function numeric(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

function stringValue(value: unknown): string | undefined {
  return typeof value === "string" && value.trim() ? value : undefined;
}

function mapRevenueSeries(payload: unknown): TimeseriesPoint[] {
  const rows = Array.isArray(payload)
    ? payload
    : ((payload as { results?: unknown[] } | null)?.results ?? []);
  return rows
    .map((row) => {
      const record = asRecord(row);
      const period = stringValue(record.period) ?? stringValue(record.date);
      if (!period) return null;
      const amount = numeric(record.amount_cents) ?? numeric(record.amount) ?? 0;
      return {
        date: period.slice(0, 7),
        revenue: amount,
        aiUsage: 0,
      };
    })
    .filter((point): point is TimeseriesPoint => point !== null)
    .sort((a, b) => a.date.localeCompare(b.date));
}

function mapAiSeries(payload: unknown): TimeseriesPoint[] {
  const rows = Array.isArray(payload)
    ? payload
    : ((payload as { results?: unknown[] } | null)?.results ?? []);
  return rows
    .map((row) => {
      const record = asRecord(row);
      const period = stringValue(record.period) ?? stringValue(record.date);
      if (!period) return null;
      const tokens = numeric(record.tokens) ?? numeric(record.ai_tokens) ?? 0;
      return {
        date: period.slice(0, 7),
        revenue: 0,
        aiUsage: tokens,
      };
    })
    .filter((point): point is TimeseriesPoint => point !== null);
}

function mergeSeries(
  revenuePoints: TimeseriesPoint[],
  aiPoints: TimeseriesPoint[],
): TimeseriesPoint[] {
  const merged = new Map<string, TimeseriesPoint>();
  for (const point of revenuePoints) {
    merged.set(point.date, { ...point });
  }
  for (const point of aiPoints) {
    const existing = merged.get(point.date);
    if (existing) existing.aiUsage = point.aiUsage;
    else merged.set(point.date, { ...point });
  }
  return [...merged.values()].sort((a, b) => a.date.localeCompare(b.date));
}

function ratioToPercent(value: unknown): number | null {
  const parsed = numeric(value);
  if (parsed === null) return null;
  return parsed <= 1 ? parsed * 100 : parsed;
}

export async function fetchAnalyticsOverview(
  organizationId?: string | null,
): Promise<AnalyticsOverview> {
  if (isDemoMode()) return demoOverview();

  const [
    overviewResult,
    revenueResult,
    retentionResult,
    aiUsageResult,
    satisfactionResult,
    performanceResult,
  ] = await Promise.allSettled([
    api.get<Record<string, unknown>>(withOrg(API_ENDPOINTS.analytics.overview, organizationId)),
    api.get<unknown>(withOrg(API_ENDPOINTS.analytics.revenue, organizationId)),
    api.get<Record<string, unknown>>(withOrg(API_ENDPOINTS.analytics.retention, organizationId)),
    api.get<Record<string, unknown>>(withOrg(API_ENDPOINTS.analytics.aiUsage, organizationId)),
    api.get<Record<string, unknown>>(withOrg(API_ENDPOINTS.analytics.satisfaction, organizationId)),
    api.get<Record<string, unknown>>(withOrg(API_ENDPOINTS.analytics.performance, organizationId)),
  ]);

  // The overview is the primary request; surface a real error state when it fails.
  if (overviewResult.status === "rejected") {
    throw overviewResult.reason;
  }
  const overview = asRecord(overviewResult.value);

  const revenueData = revenueResult.status === "fulfilled" ? revenueResult.value : null;
  const retention = retentionResult.status === "fulfilled" ? asRecord(retentionResult.value) : null;
  const aiUsage = aiUsageResult.status === "fulfilled" ? asRecord(aiUsageResult.value) : null;
  const satisfaction =
    satisfactionResult.status === "fulfilled" ? asRecord(satisfactionResult.value) : null;
  const performance =
    performanceResult.status === "fulfilled" ? asRecord(performanceResult.value) : null;

  const reasons: AnalyticsReasons = {};
  const availability: AnalyticsAvailability = {
    revenue: false,
    churn: false,
    retention: false,
    aiUsage: false,
    csat: false,
    automation: false,
  };

  const paidInvoiceCount = numeric(overview.paid_invoice_count) ?? 0;
  const paidRevenue = numeric(overview.paid_invoice_total_cents) ?? 0;
  availability.revenue = paidInvoiceCount > 0;
  if (!availability.revenue) {
    reasons.revenue =
      revenueResult.status === "rejected"
        ? "Could not load invoice revenue."
        : "No paid invoices have been recorded yet.";
  }

  const churnRate = numeric(overview.churn_rate);
  const churnAvailable = overview.churn_available === true;
  const churn = churnAvailable ? ratioToPercent(churnRate) : null;
  availability.churn = churnAvailable && churn !== null;
  if (!availability.churn) {
    reasons.churn = "No subscriptions have been recorded yet.";
  }

  const retentionRaw = retention ? numeric(retention.retention_rate) : null;
  const retentionAvailable = retention?.available === true && retentionRaw !== null;
  const retentionPercent = retentionAvailable ? ratioToPercent(retentionRaw) : null;
  availability.retention = retentionAvailable && retentionPercent !== null;
  if (!availability.retention) {
    reasons.retention =
      retentionResult.status === "rejected"
        ? "Could not load retention data."
        : (stringValue(retention?.reason) ?? "No subscription history is available yet.");
  }

  const aiTokens = numeric(aiUsage?.tokens) ?? numeric(overview.ai_tokens) ?? 0;
  const aiSeries = mapAiSeries(aiUsage?.series ?? []);
  const revenueSeries = mapRevenueSeries(revenueData ?? []);
  const hasAiSeries = aiSeries.some((point) => point.aiUsage > 0);
  availability.aiUsage = aiTokens > 0 || hasAiSeries;
  if (!availability.aiUsage) {
    reasons.aiUsage =
      aiUsageResult.status === "rejected"
        ? "Could not load AI usage."
        : "No AI usage has been recorded yet.";
  }

  const csatValue = numeric(satisfaction?.csat);
  const csatAvailable = satisfaction?.available === true && csatValue !== null;
  availability.csat = csatAvailable;
  if (!availability.csat) {
    reasons.csat =
      satisfactionResult.status === "rejected"
        ? "Could not load client satisfaction."
        : (stringValue(satisfaction?.reason) ?? "No rated client feedback has been recorded yet.");
  }

  const automationRateRaw = numeric(performance?.automation_success_rate);
  const automationAvailable =
    performance?.automation_available === true && automationRateRaw !== null;
  const automationSuccessRate = automationAvailable ? ratioToPercent(automationRateRaw) : null;
  availability.automation = automationAvailable && automationSuccessRate !== null;
  if (!availability.automation) {
    reasons.automation =
      performanceResult.status === "rejected"
        ? "Could not load automation performance."
        : "No workflow runs have been recorded yet.";
  }
  if (performance?.latency_available !== true) {
    reasons.latency =
      stringValue(performance?.latency_reason) ??
      "Request latency is not instrumented on this deployment.";
  }

  const kpis: AnalyticsKpis = {
    mrr: numeric(overview.mrr) ?? 0,
    arr: numeric(overview.arr) ?? 0,
    paidRevenue,
    paidInvoiceCount,
    aiUsage: aiTokens,
    churn,
    retention: retentionPercent,
    csat: csatAvailable ? csatValue : null,
    automationSuccessRate,
    automationRuns: numeric(performance?.automation_runs) ?? 0,
  };

  return {
    kpis,
    series: mergeSeries(revenueSeries, aiSeries),
    availability,
    reasons,
  };
}
