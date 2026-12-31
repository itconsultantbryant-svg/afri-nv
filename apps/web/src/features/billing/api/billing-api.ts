import { api, getAccessToken } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { pickIso, pickNumber, pickString, unwrapList, withOrg } from "@/lib/api/org";
import { API_URL, isDemoMode } from "@/lib/constants";
import { ALL_PUBLIC_PLANS, DEFAULT_TRIAL, LEGACY_PLAN_CODES } from "@/config/plans";
import type {
  AttachCardInput,
  BillingPlan,
  CheckoutInput,
  CouponInput,
  CouponRedeemResult,
  CreateManualPaymentInput,
  InitiateOnlinePaymentInput,
  Invoice,
  ManualPaymentInstructions,
  ManualPaymentRequest,
  OnlinePayment,
  OnlinePaymentOptions,
  Subscription,
  TokenUsageLimits,
  UsageMeter,
} from "@/features/billing/types";

// Demo mode mirrors the canonical catalog so local screens never show stale prices.
const demoPlans: BillingPlan[] = ALL_PUBLIC_PLANS.map((plan) => ({
  id: plan.code,
  name: plan.name,
  description: plan.tagline,
  priceMonthly: plan.priceMonthly,
  amountCents: plan.amountCents,
  interval: plan.interval,
  currency: "USD",
  features: plan.features,
  highlighted: plan.highlighted,
  recommended: plan.highlighted,
}));

function mapPlanFeatures(raw: Record<string, unknown>): string[] {
  if (Array.isArray(raw.features)) return raw.features.map(String);
  if (raw.features && typeof raw.features === "object") {
    const record = raw.features as Record<string, unknown>;
    if (Array.isArray(record.highlights)) return record.highlights.map(String);
    return Object.entries(record)
      .filter(
        ([key, value]) =>
          (typeof value === "string" || typeof value === "number") &&
          !["public", "legacy", "tagline", "seats", "ai_tokens", "unlimited_trial"].includes(key),
      )
      .map(([key, value]) => `${key.replace(/_/g, " ")}: ${String(value)}`);
  }
  return [];
}

function mapPlan(raw: Record<string, unknown>): BillingPlan {
  const featureRecord =
    raw.features && typeof raw.features === "object" && !Array.isArray(raw.features)
      ? (raw.features as Record<string, unknown>)
      : {};
  const rawInterval = pickString(raw, "interval") || String(featureRecord.interval ?? "");
  const interval: "month" | "year" = rawInterval === "year" ? "year" : "month";
  const rawAmount = pickNumber(raw, "amount_cents", "amountCents");
  const amountCents =
    rawAmount > 0
      ? rawAmount
      : Math.round(pickNumber(raw, "priceMonthly", "price_monthly", "amount") * 100);
  const priceMonthly =
    amountCents > 0
      ? interval === "year"
        ? Math.round(amountCents / 12) / 100
        : amountCents / 100
      : pickNumber(raw, "priceMonthly", "price_monthly", "amount");
  const code = pickString(raw, "code", "plan_code", "id") || "plan";
  const tagline = typeof featureRecord.tagline === "string" ? featureRecord.tagline : undefined;
  const highlighted =
    Boolean(raw.highlighted ?? raw.recommended) || Boolean(featureRecord.highlighted);
  return {
    id: code,
    name: pickString(raw, "name") || "Plan",
    description: pickString(raw, "description") || tagline,
    priceMonthly,
    amountCents,
    interval,
    currency: pickString(raw, "currency") || "USD",
    features: mapPlanFeatures(raw),
    highlighted,
    recommended: highlighted,
  };
}

function mapSubscription(raw: Record<string, unknown>): Subscription {
  const periodEnd =
    pickString(raw, "currentPeriodEnd", "current_period_end", "renewsAt", "renews_at") ||
    new Date(Date.now() + 86400000 * 30).toISOString();
  const trialEnd =
    pickString(raw, "trialEnd", "trial_end") ||
    (raw.trial_end as string | null | undefined) ||
    null;
  return {
    id: String(raw.id ?? "sub"),
    planId: pickString(raw, "plan_code", "planCode", "planId", "plan_id") || "none",
    planName: pickString(raw, "planName", "plan_name", "plan_code", "name") || "None",
    status: (pickString(raw, "status") || "none") as Subscription["status"],
    currentPeriodEnd: periodEnd,
    renewsAt: periodEnd,
    seats: pickNumber(raw, "seats") || 1,
    cancelAtPeriodEnd: Boolean(raw.cancelAtPeriodEnd ?? raw.cancel_at_period_end),
    trialEnd,
    trialDaysLeft: pickNumber(raw, "trial_days_left", "trialDaysLeft") ?? 0,
    isTrialExpired: Boolean(raw.is_trial_expired ?? raw.isTrialExpired),
    paymentMethod: pickString(raw, "paymentMethod", "payment_method") || undefined,
    cardLast4: pickString(raw, "cardLast4", "card_last4") || undefined,
    cardBrand: pickString(raw, "cardBrand", "card_brand") || undefined,
    autoCharge: Boolean(raw.autoCharge ?? raw.auto_charge ?? true),
    planInterval: pickString(raw, "plan_interval", "planInterval") === "year" ? "year" : "month",
    amountCents: pickNumber(raw, "amount_cents", "amountCents") || undefined,
    gracePeriodEndsAt: pickString(raw, "grace_period_ends_at", "gracePeriodEndsAt") || null,
    renewalAttempts: pickNumber(raw, "renewal_attempts", "renewalAttempts") || 0,
    lastRenewalError: pickString(raw, "last_renewal_error", "lastRenewalError") || undefined,
  };
}

function mapInvoice(raw: Record<string, unknown>, index = 0): Invoice {
  const amountCents = pickNumber(raw, "amount_cents", "amountCents");
  return {
    id: String(raw.id ?? "").trim() || `invoice-${index}`,
    number: pickString(raw, "number", "invoice_number") || String(raw.id ?? index),
    amount: amountCents > 0 ? amountCents / 100 : pickNumber(raw, "amount", "total"),
    currency: pickString(raw, "currency") || "USD",
    status: (pickString(raw, "status") || "open") as Invoice["status"],
    issuedAt: pickIso(raw, "issuedAt", "issued_at", "created_at"),
    pdfUrl: pickString(raw, "pdfUrl", "pdf_url", "hosted_url") || undefined,
    hostedUrl: pickString(raw, "hostedUrl", "hosted_url") || undefined,
    receiptNumber: pickString(raw, "receiptNumber", "receipt_number") || undefined,
    receiptUrl: pickString(raw, "receiptUrl", "receipt_url") || undefined,
    paymentProvider: pickString(raw, "paymentProvider", "payment_provider") || undefined,
    paymentReference: pickString(raw, "paymentReference", "payment_reference") || undefined,
    emailedTo: pickString(raw, "emailedTo", "emailed_to") || undefined,
  };
}

function mapMeter(raw: Record<string, unknown>, index = 0): UsageMeter {
  const metric = pickString(raw, "metric", "label", "name") || `usage-${index}`;
  const quantity = pickNumber(raw, "quantity", "used", "current");
  return {
    id: String(raw.id ?? metric),
    label: metric,
    used: quantity,
    limit: pickNumber(raw, "limit", "max") || Math.max(quantity, 1),
    unit: pickString(raw, "unit") || "",
  };
}

export async function fetchSubscription(
  organizationId?: string | null,
): Promise<Subscription | null> {
  if (!organizationId) return null;
  if (isDemoMode()) {
    return {
      id: "sub-demo",
      planId: "business",
      planName: "Business",
      status: "active",
      currentPeriodEnd: new Date(Date.now() + 86400000 * 20).toISOString(),
      seats: 12,
      cancelAtPeriodEnd: false,
    };
  }
  try {
    const payload = await api.get<Record<string, unknown>>(
      withOrg(API_ENDPOINTS.billing.subscription, organizationId),
    );
    if (!payload || payload.subscription === null) return null;
    const raw =
      payload.subscription && typeof payload.subscription === "object"
        ? (payload.subscription as Record<string, unknown>)
        : payload;
    if (!raw.id && !raw.plan_code && !raw.plan_id) return null;
    return mapSubscription(raw);
  } catch {
    return null;
  }
}

export async function fetchPlans(organizationId?: string | null): Promise<BillingPlan[]> {
  if (isDemoMode()) return demoPlans;
  try {
    const payload = await api.get<
      Record<string, unknown>[] | { results: Record<string, unknown>[] }
    >(withOrg(API_ENDPOINTS.billing.plans, organizationId));
    const list = unwrapList(payload).map(mapPlan);
    const legacy = new Set<string>(LEGACY_PLAN_CODES);
    const current = list.filter((plan) => !legacy.has(plan.id));
    const visible = current.length > 0 ? current : list;
    return visible.length > 0 ? visible : demoPlans;
  } catch {
    return demoPlans;
  }
}

export async function fetchInvoices(organizationId?: string | null): Promise<Invoice[]> {
  if (!organizationId) return [];
  if (isDemoMode()) {
    const now = Date.now();
    return [
      {
        id: "inv-1",
        number: "INV-1001",
        amount: 49,
        currency: "USD",
        status: "paid",
        issuedAt: new Date(now - 86400000 * 30).toISOString(),
      },
      {
        id: "inv-2",
        number: "INV-1002",
        amount: 49,
        currency: "USD",
        status: "paid",
        issuedAt: new Date(now - 86400000 * 60).toISOString(),
      },
    ];
  }
  try {
    const payload = await api.get<
      Record<string, unknown>[] | { results: Record<string, unknown>[] }
    >(withOrg(API_ENDPOINTS.billing.invoices, organizationId));
    return unwrapList(payload).map(mapInvoice);
  } catch {
    return [];
  }
}

export async function openInvoiceDocument(
  invoiceId: string,
  kind: "invoice" | "receipt",
  download = false,
): Promise<void> {
  const previewWindow = !download ? window.open("", "_blank", "noopener,noreferrer") : null;
  const base = API_URL.replace(/\/$/, "");
  const response = await fetch(
    `${base}/billing/invoices/${encodeURIComponent(invoiceId)}/${kind}/${download ? "?download=1" : ""}`,
    { headers: { Authorization: `Bearer ${getAccessToken() ?? ""}` } },
  );
  if (!response.ok) {
    previewWindow?.close();
    throw new Error(`Unable to open ${kind}.`);
  }
  const objectUrl = URL.createObjectURL(await response.blob());
  if (download) {
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = `${kind}-${invoiceId}.pdf`;
    anchor.click();
  } else if (previewWindow) {
    previewWindow.location.href = objectUrl;
  }
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
}

export async function fetchUsage(organizationId?: string | null): Promise<UsageMeter[]> {
  if (!organizationId) return [];
  if (isDemoMode()) {
    return [
      { id: "seats", label: "Seats", used: 12, limit: 20, unit: "seats" },
      {
        id: "tokens",
        label: "AI tokens",
        used: 42000,
        limit: 100000,
        unit: "tokens",
      },
      {
        id: "workflows",
        label: "Workflow runs",
        used: 180,
        limit: 500,
        unit: "runs",
      },
    ];
  }
  try {
    const payload = await api.get<
      Record<string, unknown>[] | { results: Record<string, unknown>[] }
    >(withOrg(API_ENDPOINTS.billing.usage, organizationId));
    return unwrapList(payload).map(mapMeter);
  } catch {
    return [];
  }
}

export const fetchUsageMeters = fetchUsage;

export async function createCheckout(
  input: CheckoutInput,
  organizationId?: string | null,
): Promise<{ url?: string }> {
  if (isDemoMode()) {
    return { url: undefined };
  }
  if (!organizationId) {
    throw new Error("organization_id is required for checkout");
  }
  const payload = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.checkout, {
    plan_code: input.planId,
    organization_id: organizationId,
    ...(input.coupon ? { coupon: input.coupon } : {}),
  });
  return {
    url: pickString(payload, "url", "checkoutUrl", "checkout_url") || undefined,
  };
}

export async function startTrial(
  planCode: string,
  organizationId?: string | null,
): Promise<{ trialEnd?: string; planCode?: string; cardRequired?: boolean }> {
  if (isDemoMode()) {
    return {
      trialEnd: new Date(Date.now() + 86400000 * DEFAULT_TRIAL.days).toISOString(),
      planCode,
      cardRequired: false,
    };
  }
  if (!organizationId) {
    throw new Error("organization_id is required to start a trial");
  }
  const payload = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.startTrial, {
    plan_code: planCode,
    organization_id: organizationId,
  });
  return {
    trialEnd: pickString(payload, "trial_end", "trialEnd") || undefined,
    planCode: pickString(payload, "plan_code", "planCode") || planCode,
    cardRequired: Boolean(payload.card_required ?? payload.cardRequired ?? false),
  };
}

export async function applyCoupon(
  input: CouponInput,
  _organizationId?: string | null,
): Promise<{ applied: boolean; message: string }> {
  const code = input.code;
  if (isDemoMode()) {
    return {
      applied: code.trim().toUpperCase() === "NOVIXA20",
      message:
        code.trim().toUpperCase() === "NOVIXA20"
          ? "Coupon NOVIXA20 applied (20% off)"
          : "Invalid coupon code",
    };
  }
  const payload = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.coupon, { code });
  return {
    applied: Boolean(payload.applied ?? payload.valid),
    message:
      pickString(payload, "message", "detail") ||
      (payload.applied ? "Coupon applied" : "Coupon not applied"),
  };
}

function mapManualPayment(raw: Record<string, unknown>): ManualPaymentRequest {
  return {
    id: String(raw.id),
    organizationId: pickString(raw, "organizationId", "organization_id"),
    organizationName: pickString(raw, "organizationName", "organization_name") || undefined,
    planCode: pickString(raw, "planCode", "plan_code"),
    planName: pickString(raw, "planName", "plan_name") || pickString(raw, "plan_code"),
    provider: (pickString(raw, "provider") || "mtn_momo") as ManualPaymentRequest["provider"],
    status: (pickString(raw, "status") || "pending") as ManualPaymentRequest["status"],
    amountCents: pickNumber(raw, "amountCents", "amount_cents"),
    currency: pickString(raw, "currency") || "USD",
    reference: pickString(raw, "reference"),
    payerPhone: pickString(raw, "payerPhone", "payer_phone"),
    payerName: pickString(raw, "payerName", "payer_name") || undefined,
    transactionId: pickString(raw, "transactionId", "transaction_id"),
    notes: pickString(raw, "notes") || undefined,
    rejectionReason: pickString(raw, "rejectionReason", "rejection_reason") || undefined,
    requestedByEmail: pickString(raw, "requestedByEmail", "requested_by_email") || undefined,
    createdAt: pickIso(raw, "createdAt", "created_at"),
  };
}

function mapOnlineOptions(raw: unknown): OnlinePaymentOptions | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const row = raw as Record<string, unknown>;
  const providersRaw = Array.isArray(row.providers) ? row.providers : [];
  const card = (row.card ?? {}) as Record<string, unknown>;
  return {
    online: Boolean(row.online),
    providers: providersRaw.map((item) => {
      const provider = item as Record<string, unknown>;
      return {
        id: (pickString(provider, "id") || "mtn_momo") as "mtn_momo" | "orange_money",
        label: pickString(provider, "label") || "Mobile Money",
        online: Boolean(provider.online),
      };
    }),
    card: {
      online: Boolean(card.online),
      label: pickString(card, "label") || "Card",
      note: pickString(card, "note") || undefined,
    },
    currency: pickString(row, "currency") || "USD",
  };
}

function mapOnlinePayment(raw: Record<string, unknown>): OnlinePayment {
  const checkout = (raw.checkout ?? {}) as Record<string, unknown>;
  return {
    id: pickString(raw, "id"),
    reference: pickString(raw, "reference"),
    provider: pickString(raw, "provider") || "winlib",
    providerPaymentId: pickString(raw, "provider_payment_id", "providerPaymentId"),
    method: (pickString(raw, "method") || "mtn_momo") as OnlinePayment["method"],
    status: (pickString(raw, "status") || "queued") as OnlinePayment["status"],
    amountCents: pickNumber(raw, "amount_cents", "amountCents") ?? 0,
    currency: pickString(raw, "currency") || "USD",
    planCode: pickString(raw, "plan_code", "planCode") || undefined,
    planName: pickString(raw, "plan_name", "planName") || undefined,
    failureCode: pickString(raw, "failure_code", "failureCode") || undefined,
    failureReason: pickString(raw, "failure_reason", "failureReason") || undefined,
    checkout: {
      client_secret: pickString(checkout, "client_secret") || undefined,
      publishable_key: pickString(checkout, "publishable_key") || undefined,
    },
    invoiceId: pickString(raw, "invoice_id", "invoiceId") || null,
    paidAt: pickIso(raw, "paid_at", "paidAt") || null,
    createdAt: pickIso(raw, "created_at", "createdAt"),
  };
}

export async function fetchManualPaymentInstructions(): Promise<ManualPaymentInstructions> {
  if (isDemoMode()) {
    return {
      currency: "USD",
      providers: [
        {
          id: "mtn_momo",
          name: "MTN Mobile Money",
          number: "670000000",
          accountName: "Novixa",
        },
        {
          id: "orange_money",
          name: "Orange Money",
          number: "690000000",
          accountName: "Novixa",
        },
      ],
      steps: [
        "Choose a plan and payment method.",
        "Send the exact USD amount using the payment reference.",
        "Submit your transaction ID for admin approval.",
      ],
    };
  }
  const raw = await api.get<Record<string, unknown>>(
    API_ENDPOINTS.billing.manualPaymentInstructions,
  );
  const providersRaw = Array.isArray(raw.providers) ? raw.providers : [];
  return {
    currency: pickString(raw, "currency") || "USD",
    online: mapOnlineOptions(raw.online),
    providers: providersRaw.map((item) => {
      const row = item as Record<string, unknown>;
      return {
        id: (pickString(row, "id") || "mtn_momo") as ManualPaymentRequest["provider"],
        name: pickString(row, "name") || "Mobile Money",
        number: pickString(row, "number"),
        accountName: pickString(row, "accountName", "account_name") || "Novixa",
      };
    }),
    steps: Array.isArray(raw.steps) ? raw.steps.map(String) : [],
  };
}

export async function fetchManualPayments(
  organizationId?: string | null,
): Promise<ManualPaymentRequest[]> {
  if (!organizationId) return [];
  if (isDemoMode()) return [];
  const payload = await api.get<Record<string, unknown>[] | { results: Record<string, unknown>[] }>(
    withOrg(API_ENDPOINTS.billing.manualPayments, organizationId),
  );
  return unwrapList(payload).map(mapManualPayment);
}

export async function createManualPayment(
  input: CreateManualPaymentInput,
  organizationId?: string | null,
): Promise<ManualPaymentRequest> {
  if (!organizationId) {
    throw new Error("organization_id is required for mobile money payment");
  }
  if (isDemoMode()) {
    return {
      id: `demo-${Date.now()}`,
      organizationId,
      planCode: input.planId,
      planName: input.planId,
      provider: input.provider,
      status: "submitted",
      amountCents: 0,
      currency: "USD",
      reference: `NVX-DEMO`,
      payerPhone: input.payerPhone,
      transactionId: input.transactionId,
      createdAt: new Date().toISOString(),
    };
  }
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.manualPayments, {
    organization_id: organizationId,
    plan_code: input.planId,
    provider: input.provider,
    payer_phone: input.payerPhone,
    payer_name: input.payerName ?? "",
    transaction_id: input.transactionId,
    notes: input.notes ?? "",
  });
  return mapManualPayment(raw);
}

export async function updatePaymentMethod(
  input: AttachCardInput,
  organizationId?: string | null,
): Promise<Subscription> {
  if (!organizationId) {
    throw new Error("organization_id is required to update a payment method");
  }
  if (isDemoMode()) {
    return attachCard(input, organizationId);
  }
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.updatePaymentMethod, {
    organization_id: organizationId,
    payment_method_ref: input.paymentMethodRef,
    card_last4: input.cardLast4 ?? "",
    card_brand: input.cardBrand ?? "",
  });
  return mapSubscription(raw);
}

export async function cancelSubscription(
  organizationId?: string | null,
): Promise<{ effectiveAt?: string | null; status?: string }> {
  if (!organizationId) {
    throw new Error("organization_id is required to cancel a subscription");
  }
  if (isDemoMode()) {
    return { status: "active" };
  }
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.cancelSubscription, {
    organization_id: organizationId,
  });
  return {
    effectiveAt: pickString(raw, "effective_at", "effectiveAt") || null,
    status: pickString(raw, "status") || undefined,
  };
}

export async function reactivateSubscription(
  organizationId?: string | null,
): Promise<{ status?: string }> {
  if (!organizationId) {
    throw new Error("organization_id is required to reactivate a subscription");
  }
  if (isDemoMode()) {
    return { status: "active" };
  }
  const raw = await api.post<Record<string, unknown>>(
    API_ENDPOINTS.billing.reactivateSubscription,
    { organization_id: organizationId },
  );
  return { status: pickString(raw, "status") || undefined };
}

export async function attachCard(
  input: AttachCardInput,
  organizationId?: string | null,
): Promise<Subscription> {
  if (!organizationId) {
    throw new Error("organization_id is required to attach a card");
  }
  if (isDemoMode()) {
    return {
      id: "sub-demo",
      planId: "solo",
      planName: "Solo",
      status: "trialing",
      currentPeriodEnd: new Date(Date.now() + 86400000 * DEFAULT_TRIAL.days).toISOString(),
      trialEnd: new Date(Date.now() + 86400000 * DEFAULT_TRIAL.days).toISOString(),
      seats: 1,
      paymentMethod: "card",
      cardLast4: input.cardLast4 || "4242",
      cardBrand: input.cardBrand || "visa",
      autoCharge: true,
    };
  }
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.attachCard, {
    organization_id: organizationId,
    payment_method_ref: input.paymentMethodRef,
    card_last4: input.cardLast4 ?? "",
    card_brand: input.cardBrand ?? "",
    plan_code: input.planCode ?? "",
  });
  return mapSubscription(raw);
}

export async function initiateOnlinePayment(
  input: InitiateOnlinePaymentInput,
  organizationId?: string | null,
): Promise<OnlinePayment> {
  if (!organizationId) {
    throw new Error("organization_id is required for an online payment");
  }
  if (isDemoMode()) {
    return {
      id: `demo-intent-${Date.now()}`,
      reference: "NOVIXA-DEMO",
      provider: "winlib",
      providerPaymentId: "pay_demo",
      method: input.method,
      status: "pending",
      amountCents: 0,
      currency: "USD",
      planCode: input.planId,
      createdAt: new Date().toISOString(),
    };
  }
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.onlinePayments, {
    organization_id: organizationId,
    plan_code: input.planId,
    method: input.method,
    phone: input.phone ?? "",
  });
  return mapOnlinePayment(raw);
}

export async function fetchOnlinePaymentStatus(
  intentId: string,
  organizationId?: string | null,
): Promise<OnlinePayment> {
  const raw = await api.get<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.billing.onlinePaymentStatus(intentId), organizationId),
  );
  return mapOnlinePayment(raw);
}

function mapTokenUsageLimits(raw: Record<string, unknown>): TokenUsageLimits {
  const daily = (raw.daily ?? {}) as Record<string, unknown>;
  const monthly = (raw.monthly ?? {}) as Record<string, unknown>;
  const toLimit = (row: Record<string, unknown>) => ({
    used: Number(row.used ?? 0),
    limit: Number(row.limit ?? 0),
    remaining: row.remaining === null || row.remaining === undefined ? null : Number(row.remaining),
    customLimit: Number(row.custom_limit ?? row.customLimit ?? 0),
  });
  return {
    planCode: pickString(raw, "plan_code", "planCode") || "free",
    allowed: Boolean(raw.allowed),
    blockedReason: pickString(raw, "blocked_reason", "blockedReason"),
    daily: toLimit(daily),
    monthly: toLimit(monthly),
    settingsUrl: pickString(raw, "settings_url", "settingsUrl"),
    upgradeUrl: pickString(raw, "upgrade_url", "upgradeUrl"),
  };
}

export async function fetchTokenUsageLimits(
  organizationId?: string | null,
): Promise<TokenUsageLimits> {
  const raw = await api.get<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.billing.usageLimits, organizationId),
  );
  return mapTokenUsageLimits(raw);
}

export async function updateDailyTokenLimit(
  dailyLimit: number,
  organizationId?: string | null,
): Promise<TokenUsageLimits> {
  const raw = await api.patch<Record<string, unknown>>(API_ENDPOINTS.billing.usageLimits, {
    organization_id: organizationId,
    daily_limit: dailyLimit,
  });
  return mapTokenUsageLimits(raw);
}

export async function redeemCoupon(
  code: string,
  planCode: string,
  organizationId?: string | null,
): Promise<CouponRedeemResult> {
  if (!organizationId) throw new Error("organization_id is required to redeem a coupon");
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.billing.couponRedeem, {
    organization_id: organizationId,
    code,
    plan_code: planCode,
  });
  return {
    fullyCovered: Boolean(raw.fully_covered ?? raw.fullyCovered),
    coupon: pickString(raw, "coupon"),
    planCode: pickString(raw, "plan_code", "planCode"),
    discountCents: pickNumber(raw, "discount_cents", "discountCents") ?? 0,
    amountDueCents: pickNumber(raw, "amount_due_cents", "amountDueCents") ?? 0,
    message: pickString(raw, "message"),
    subscriptionId: pickString(raw, "subscription_id", "subscriptionId") || undefined,
    invoiceId: pickString(raw, "invoice_id", "invoiceId") || undefined,
  };
}
