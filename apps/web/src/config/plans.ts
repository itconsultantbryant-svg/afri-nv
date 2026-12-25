/**
 * Canonical public pricing. Keep in sync with the backend plan catalog
 * (`DEFAULT_PLANS` in apps/api/apps/billing/application/services.py).
 * The public catalog endpoint overrides prices/availability at runtime.
 */
export const PLAN_CODES = ["solo", "business", "agency"] as const;
export const ANNUAL_PLAN_CODES = ["solo_annual", "business_annual", "agency_annual"] as const;

/** Kept in the database for existing subscriptions, hidden from new checkouts. */
export const LEGACY_PLAN_CODES = ["starter", "pro", "business_legacy"] as const;

export type PlanCode = (typeof PLAN_CODES)[number];
export type AnnualPlanCode = (typeof ANNUAL_PLAN_CODES)[number];
export type PublicPlanCode = PlanCode | AnnualPlanCode;
export type PlanInterval = "month" | "year";

export type PublicPlan = {
  code: PublicPlanCode;
  name: string;
  amountCents: number;
  /** Monthly-equivalent price in USD (annual plans divide the yearly price by 12). */
  priceMonthly: number;
  interval: PlanInterval;
  basePlan: PlanCode;
  annual?: boolean;
  tagline: string;
  seats: number;
  highlighted?: boolean;
  features: string[];
  cta: string;
};

export const PUBLIC_PLANS: readonly PublicPlan[] = [
  {
    code: "solo",
    name: "Solo",
    amountCents: 1900,
    priceMonthly: 19,
    interval: "month",
    basePlan: "solo",
    tagline: "For one operator who wants AI doing the busywork.",
    seats: 1,
    features: [
      "1 workspace seat",
      "AI Assistant + knowledge base",
      "Workflow Studio and automations",
      "Email support",
    ],
    cta: "Start with Solo",
  },
  {
    code: "business",
    name: "Business",
    amountCents: 4900,
    priceMonthly: 49,
    interval: "month",
    basePlan: "business",
    tagline: "For small teams running sales, support, and delivery together.",
    seats: 10,
    highlighted: true,
    features: [
      "Up to 10 seats",
      "CRM, Approvals, Support inbox & Marketing Studio",
      "WhatsApp Business integration & shared automations",
      "Priority email support",
    ],
    cta: "Start with Business",
  },
  {
    code: "agency",
    name: "Agency",
    amountCents: 9900,
    priceMonthly: 99,
    interval: "month",
    basePlan: "agency",
    tagline: "For agencies and multi-client teams that need room to grow.",
    seats: 25,
    features: [
      "Up to 25 seats",
      "Everything in Business, plus client operations",
      "AI agents for multi-client operations",
      "Assisted onboarding and priority support",
    ],
    cta: "Start with Agency",
  },
] as const;

export const PUBLIC_ANNUAL_PLANS: readonly PublicPlan[] = [
  {
    code: "solo_annual",
    name: "Solo Annual",
    amountCents: 19000,
    priceMonthly: 15.83,
    interval: "year",
    basePlan: "solo",
    annual: true,
    tagline: "Solo billed yearly — two months free.",
    seats: 1,
    features: [
      "1 workspace seat",
      "AI Assistant + knowledge base",
      "Workflow Studio and automations",
      "Email support",
      "2 months free vs monthly",
    ],
    cta: "Start with Solo Annual",
  },
  {
    code: "business_annual",
    name: "Business Annual",
    amountCents: 49000,
    priceMonthly: 40.83,
    interval: "year",
    basePlan: "business",
    annual: true,
    tagline: "Business billed yearly — two months free.",
    seats: 10,
    highlighted: true,
    features: [
      "Up to 10 seats",
      "CRM, Approvals, Support inbox & Marketing Studio",
      "WhatsApp Business integration & shared automations",
      "Priority email support",
      "2 months free vs monthly",
    ],
    cta: "Start with Business Annual",
  },
  {
    code: "agency_annual",
    name: "Agency Annual",
    amountCents: 99000,
    priceMonthly: 82.5,
    interval: "year",
    basePlan: "agency",
    annual: true,
    tagline: "Agency billed yearly — two months free.",
    seats: 25,
    features: [
      "Up to 25 seats",
      "Everything in Business, plus client operations",
      "AI agents for multi-client operations",
      "Assisted onboarding and priority support",
      "2 months free vs monthly",
    ],
    cta: "Start with Agency Annual",
  },
] as const;

export const ALL_PUBLIC_PLANS: readonly PublicPlan[] = [
  ...PUBLIC_PLANS,
  ...PUBLIC_ANNUAL_PLANS,
] as const;

export const DEFAULT_TRIAL = {
  days: 30,
  requiresCard: false,
} as const;

export function plansForInterval(interval: PlanInterval): readonly PublicPlan[] {
  return interval === "year" ? PUBLIC_ANNUAL_PLANS : PUBLIC_PLANS;
}

export function findPublicPlan(code: string | null | undefined): PublicPlan | undefined {
  if (!code) return undefined;
  const normalized = code.toLowerCase();
  return ALL_PUBLIC_PLANS.find((plan) => plan.code === normalized);
}

export function planSignupHref(code: string): string {
  return `/register?plan=${encodeURIComponent(code)}`;
}

/** Links a pricing CTA to Assisted Setup with the chosen plan pre-selected. */
export function assistedSetupHref(code: string): string {
  const base = code.replace(/_annual$/, "");
  return `/?plan=${encodeURIComponent(base)}#setup`;
}

export function planIntervalLabel(interval: PlanInterval): string {
  return interval === "year" ? "year" : "month";
}

export function formatPlanPrice(amountCents: number, currency = "USD"): string {
  const amount = amountCents / 100;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency.toUpperCase(),
    maximumFractionDigits: amount % 1 === 0 ? 0 : 2,
  }).format(amount);
}
