/**
 * Canonical public pricing. Keep in sync with the backend plan catalog
 * (`DEFAULT_PLANS` in apps/api/apps/billing/application/services.py).
 * The public catalog endpoint overrides prices/availability at runtime.
 */
export const PLAN_CODES = ["solo", "business", "agency"] as const;

/** Kept in the database for existing subscriptions, hidden from new checkouts. */
export const LEGACY_PLAN_CODES = ["starter", "pro", "business_legacy"] as const;

export type PlanCode = (typeof PLAN_CODES)[number];

export type PublicPlan = {
  code: PlanCode;
  name: string;
  amountCents: number;
  priceMonthly: number;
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
    tagline: "For small teams running sales, support, and delivery together.",
    seats: 10,
    highlighted: true,
    features: [
      "Up to 10 seats",
      "CRM, Support inbox, and Marketing Studio",
      "Shared knowledge and automations",
      "Priority email support",
    ],
    cta: "Start with Business",
  },
  {
    code: "agency",
    name: "Agency",
    amountCents: 9900,
    priceMonthly: 99,
    tagline: "For agencies and multi-client teams that need room to grow.",
    seats: 25,
    features: [
      "Up to 25 seats",
      "Unlimited workspaces and organizations",
      "AI agents for client operations",
      "Assisted onboarding and priority support",
    ],
    cta: "Start with Agency",
  },
] as const;

export const DEFAULT_TRIAL = {
  days: 14,
  requiresCard: false,
} as const;

export function findPublicPlan(code: string | null | undefined): PublicPlan | undefined {
  if (!code) return undefined;
  return PUBLIC_PLANS.find((plan) => plan.code === code.toLowerCase());
}

export function planSignupHref(code: string): string {
  return `/register?plan=${encodeURIComponent(code)}`;
}

export function formatPlanPrice(amountCents: number, currency = "USD"): string {
  const amount = amountCents / 100;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: currency.toUpperCase(),
    maximumFractionDigits: amount % 1 === 0 ? 0 : 2,
  }).format(amount);
}
