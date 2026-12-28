export type AnalyticsKpis = {
  mrr: number;
  arr: number;
  paidRevenue: number;
  paidInvoiceCount: number;
  aiUsage: number;
  churn: number | null;
  retention: number | null;
  csat: number | null;
  automationSuccessRate: number | null;
  automationRuns: number;
};

export type TimeseriesPoint = {
  date: string;
  revenue: number;
  aiUsage: number;
};

export type AnalyticsAvailability = {
  revenue: boolean;
  churn: boolean;
  retention: boolean;
  aiUsage: boolean;
  csat: boolean;
  automation: boolean;
};

export type AnalyticsReasons = {
  revenue?: string;
  churn?: string;
  retention?: string;
  aiUsage?: string;
  csat?: string;
  automation?: string;
  latency?: string;
};

export type AnalyticsOverview = {
  kpis: AnalyticsKpis;
  series: TimeseriesPoint[];
  availability: AnalyticsAvailability;
  reasons: AnalyticsReasons;
};
