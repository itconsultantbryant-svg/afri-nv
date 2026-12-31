export type BillingPlan = {
  id: string;
  name: string;
  description?: string;
  priceMonthly: number;
  amountCents?: number;
  interval?: "month" | "year";
  currency?: string;
  features: string[];
  highlighted?: boolean;
  recommended?: boolean;
};

export type Subscription = {
  id: string;
  planId: string;
  planName: string;
  status: "active" | "trialing" | "past_due" | "cancelled" | "none";
  currentPeriodEnd: string;
  renewsAt?: string;
  seats: number;
  cancelAtPeriodEnd?: boolean;
  trialEnd?: string | null;
  trialDaysLeft?: number;
  isTrialExpired?: boolean;
  paymentMethod?: string;
  cardLast4?: string;
  cardBrand?: string;
  autoCharge?: boolean;
  planInterval?: "month" | "year";
  amountCents?: number;
  gracePeriodEndsAt?: string | null;
  renewalAttempts?: number;
  lastRenewalError?: string;
};

export type Invoice = {
  id: string;
  number: string;
  amount: number;
  currency: string;
  status: "paid" | "open" | "void" | "uncollectible";
  issuedAt: string;
  pdfUrl?: string;
  hostedUrl?: string;
  receiptNumber?: string;
  receiptUrl?: string;
  paymentProvider?: string;
  paymentReference?: string;
  emailedTo?: string;
};

export type UsageMeter = {
  id: string;
  label: string;
  used: number;
  limit: number;
  unit: string;
};

export type CheckoutInput = {
  planId: string;
  interval?: "month" | "year";
  coupon?: string;
};

export type CouponInput = {
  code: string;
};

export type MobileMoneyProvider = "mtn_momo" | "orange_money";

export type OnlinePaymentMethod = MobileMoneyProvider | "card";

export type OnlinePaymentOptions = {
  online: boolean;
  providers: Array<{ id: MobileMoneyProvider; label: string; online: boolean }>;
  card: { online: boolean; label: string; note?: string };
  currency: string;
};

export type OnlinePayment = {
  id: string;
  reference: string;
  provider: string;
  providerPaymentId: string;
  method: OnlinePaymentMethod;
  status:
    | "queued"
    | "submitting"
    | "pending"
    | "requires_action"
    | "succeeded"
    | "failed"
    | "cancelled"
    | "unknown";
  amountCents: number;
  currency: string;
  planCode?: string;
  planName?: string;
  failureCode?: string;
  failureReason?: string;
  checkout?: { client_secret?: string; publishable_key?: string };
  invoiceId?: string | null;
  paidAt?: string | null;
  createdAt: string;
};

export type InitiateOnlinePaymentInput = {
  planId: string;
  method: OnlinePaymentMethod;
  phone?: string;
};

export type ManualPaymentInstructions = {
  currency: string;
  online?: OnlinePaymentOptions;
  providers: Array<{
    id: MobileMoneyProvider;
    name: string;
    number: string;
    accountName: string;
  }>;
  steps: string[];
};

export type ManualPaymentRequest = {
  id: string;
  organizationId: string;
  organizationName?: string;
  planCode: string;
  planName: string;
  provider: MobileMoneyProvider;
  status: "pending" | "submitted" | "approved" | "rejected" | "cancelled";
  amountCents: number;
  currency: string;
  reference: string;
  payerPhone: string;
  payerName?: string;
  transactionId: string;
  notes?: string;
  rejectionReason?: string;
  requestedByEmail?: string;
  createdAt: string;
};

export type CreateManualPaymentInput = {
  planId: string;
  provider: MobileMoneyProvider;
  payerPhone: string;
  payerName?: string;
  transactionId: string;
  notes?: string;
};

export type AttachCardInput = {
  paymentMethodRef: string;
  cardLast4?: string;
  cardBrand?: string;
  planCode?: string;
};

export type TokenUsageLimits = {
  planCode: string;
  allowed: boolean;
  blockedReason: string;
  daily: { used: number; limit: number; remaining: number | null; customLimit: number };
  monthly: { used: number; limit: number; remaining: number | null };
  settingsUrl: string;
  upgradeUrl: string;
};

export type CouponRedeemResult = {
  fullyCovered: boolean;
  coupon: string;
  planCode: string;
  discountCents: number;
  amountDueCents: number;
  message: string;
  subscriptionId?: string;
  invoiceId?: string;
};
