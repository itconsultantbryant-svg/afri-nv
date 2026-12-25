"use client";

import { useQuery } from "@tanstack/react-query";
import { plansForInterval, type PlanInterval, type PublicPlan } from "@/config/plans";
import { fetchPublicCatalog, type PublicCatalog } from "@/features/marketing/api/public-api";

export const publicCatalogKey = ["public", "catalog"] as const;

export function usePublicCatalog() {
  return useQuery({
    queryKey: publicCatalogKey,
    queryFn: ({ signal }) => fetchPublicCatalog(signal),
    staleTime: 15 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
    retry: 2,
    retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 5000),
    refetchOnMount: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  });
}

/**
 * Prefer live catalog pricing and entitlements; keep curated copy as fallback.
 * Falls back to the canonical config while the request is in flight.
 */
export function resolvePlans(
  catalog?: PublicCatalog,
  interval: PlanInterval = "month",
): PublicPlan[] {
  const canonical = plansForInterval(interval);
  if (!catalog?.plans?.length) return [...canonical];
  return canonical.map((plan) => {
    const remote = catalog.plans.find((item) => item.code === plan.code);
    if (!remote) return plan;
    const features = (remote.features ?? {}) as Record<string, unknown>;
    const highlights = Array.isArray(features.highlights)
      ? features.highlights.filter((item): item is string => typeof item === "string")
      : [];
    const seats = typeof features.seats === "number" ? features.seats : plan.seats;
    return {
      ...plan,
      name: remote.name || plan.name,
      amountCents: remote.amount_cents,
      priceMonthly:
        plan.interval === "year"
          ? Math.round(remote.amount_cents / 12) / 100
          : remote.amount_cents / 100,
      tagline: remote.tagline || plan.tagline,
      seats,
      features: highlights.length > 0 ? highlights : plan.features,
    };
  });
}

export type TrialDisplay = {
  days: number;
  /** Only true when the live catalog confirmed the policy. */
  verified: boolean;
  noCard: boolean;
};

export function resolveTrial(catalog?: PublicCatalog): TrialDisplay {
  if (!catalog?.trial) {
    return { days: 30, verified: false, noCard: false };
  }
  return {
    days: catalog.trial.days,
    verified: true,
    noCard: !catalog.trial.requires_card,
  };
}

export type PaymentMethodStatus = {
  id: "card" | "mtn_momo" | "orange_money";
  label: string;
  enabled: boolean;
  /** False while the public catalog is still loading or unavailable. */
  known: boolean;
};

const DEFAULT_PAYMENT_LABELS: Record<PaymentMethodStatus["id"], string> = {
  card: "Card",
  mtn_momo: "MTN Mobile Money",
  orange_money: "Orange Money",
};

/** Explicit live vs coming-soon state for each public payment rail. */
export function paymentMethodAvailability(catalog?: PublicCatalog): PaymentMethodStatus[] {
  const methods = catalog?.payment_methods;
  return (["card", "mtn_momo", "orange_money"] as const).map((id) => {
    const method = methods?.[id];
    return {
      id,
      label: method?.label || DEFAULT_PAYMENT_LABELS[id],
      enabled: Boolean(method?.enabled),
      known: Boolean(methods),
    };
  });
}

export function enabledPaymentLabels(catalog?: PublicCatalog): string[] {
  return paymentMethodAvailability(catalog)
    .filter((method) => method.enabled)
    .map((method) => method.label);
}
