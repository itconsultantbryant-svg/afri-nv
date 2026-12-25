import { API_URL } from "@/lib/constants";
import type { PublicPlanCode } from "@/config/plans";

export type PublicCatalogPlan = {
  id?: string;
  code: PublicPlanCode | string;
  name: string;
  amount_cents: number;
  currency: string;
  interval: string;
  trial_days: number;
  tagline?: string;
  features?: Record<string, unknown>;
  is_active?: boolean;
};

export type PublicCatalog = {
  currency: string;
  plans: PublicCatalogPlan[];
  trial: {
    days: number;
    requires_card: boolean;
  };
  payment_methods: {
    card: { enabled: boolean; label: string };
    mtn_momo: { enabled: boolean; label: string };
    orange_money: { enabled: boolean; label: string };
  };
};

export type SetupRequestInput = {
  name: string;
  email: string;
  phone?: string;
  organization_name?: string;
  plan_code?: string;
  team_size?: "solo" | "small" | "mid" | "large";
  message?: string;
  source?: string;
  pilot_interest?: boolean;
};

const base = API_URL.replace(/\/+$/, "");

export async function fetchPublicCatalog(signal?: AbortSignal): Promise<PublicCatalog> {
  const response = await fetch(`${base}/billing/catalog/`, {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });
  if (!response.ok) throw new Error("Unable to load pricing right now.");
  return (await response.json()) as PublicCatalog;
}

export async function submitSetupRequest(input: SetupRequestInput): Promise<{ detail: string }> {
  const response = await fetch(`${base}/marketing/setup-requests/`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(input),
  });
  const payload = (await response.json().catch(() => ({}))) as {
    detail?: string;
    error?: { message?: string };
  };
  if (!response.ok) {
    throw new Error(payload.error?.message ?? "We could not send your request. Try again.");
  }
  return { detail: payload.detail ?? "Request received." };
}
