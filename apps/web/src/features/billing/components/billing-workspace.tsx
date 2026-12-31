"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { CheckCircle2, CreditCard, Loader2, Smartphone, XCircle } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useAttachCard,
  useCancelSubscription,
  useCheckout,
  useReactivateSubscription,
  useStartTrial,
  useUpdatePaymentMethod,
  useCreateManualPayment,
  useInitiateOnlinePayment,
  useInvoices,
  useManualPaymentInstructions,
  useManualPayments,
  useOnlinePaymentStatus,
  usePlans,
  useSubscription,
  useUsageMeters,
} from "@/features/billing/hooks/use-billing";
import { useQueryClient } from "@tanstack/react-query";
import { billingKeys } from "@/features/billing/hooks/use-billing";
import type {
  BillingPlan,
  MobileMoneyProvider,
  OnlinePaymentMethod,
} from "@/features/billing/types";
import { DEFAULT_TRIAL } from "@/config/plans";
import { openInvoiceDocument } from "@/features/billing/api/billing-api";
import { CardPaymentForm } from "@/features/billing/components/card-payment-form";
import { CouponRedeemCard } from "@/features/billing/components/coupon-redeem-card";
import { cn } from "@/lib/utils/cn";
import { formatDate } from "@/lib/utils/format";
import { toast } from "sonner";

function formatMoney(amountCents: number) {
  const value = amountCents / 100;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: value % 1 === 0 ? 0 : 2,
  }).format(value);
}

const ONLINE_STATUS_LABELS: Record<string, string> = {
  queued: "Queued",
  submitting: "Submitting",
  pending: "Waiting for approval",
  requires_action: "Needs action",
  succeeded: "Paid",
  failed: "Failed",
  cancelled: "Cancelled",
  unknown: "Not confirmed",
};

function onlineStatusLabel(status?: string): string {
  if (!status) return "Waiting for confirmation";
  return ONLINE_STATUS_LABELS[status] ?? status.replaceAll("_", " ");
}

function humanizeProviderMessage(value?: string): string {
  if (!value) return "";
  // Provider reasons are either a sentence or an UPPER_SNAKE code.
  return value.includes("_") && !value.includes(" ")
    ? value.replaceAll("_", " ").toLowerCase()
    : value;
}

export function BillingWorkspace() {
  const { data: plans = [], isLoading: plansLoading } = usePlans();
  const { data: subscription, isLoading: subLoading } = useSubscription();
  const { data: invoices = [], isLoading: invoicesLoading } = useInvoices();
  const { data: usage = [], isLoading: usageLoading } = useUsageMeters();
  const { data: instructions } = useManualPaymentInstructions();
  const { data: manualPayments = [] } = useManualPayments();
  const createPayment = useCreateManualPayment();
  const attachCard = useAttachCard();
  const updatePaymentMethod = useUpdatePaymentMethod();
  const cancelSubscription = useCancelSubscription();
  const reactivateSubscription = useReactivateSubscription();
  const [confirmingCancel, setConfirmingCancel] = useState(false);
  const checkout = useCheckout();
  const startTrial = useStartTrial();
  const initiateOnline = useInitiateOnlinePayment();
  const queryClient = useQueryClient();

  const [selectedPlan, setSelectedPlan] = useState<BillingPlan | null>(null);
  const [provider, setProvider] = useState<MobileMoneyProvider>("mtn_momo");
  const [payerPhone, setPayerPhone] = useState("");
  const [payerName, setPayerName] = useState("");
  const [transactionId, setTransactionId] = useState("");
  const [notes, setNotes] = useState("");
  const [cardRef, setCardRef] = useState("");
  const [cardLast4, setCardLast4] = useState("");
  const [cardBrand, setCardBrand] = useState("visa");

  // Instant online checkout (Winlib: MTN MoMo / Orange Money).
  const [onlinePlan, setOnlinePlan] = useState<BillingPlan | null>(null);
  const [onlineMethod, setOnlineMethod] = useState<OnlinePaymentMethod>("mtn_momo");
  const [onlinePhone, setOnlinePhone] = useState("");
  const [intentId, setIntentId] = useState<string | null>(null);
  const { data: onlinePayment } = useOnlinePaymentStatus(intentId);
  const settledIntent = useRef<string | null>(null);
  const [cardSession, setCardSession] = useState<{
    clientSecret: string;
    publishableKey: string;
  } | null>(null);

  useEffect(() => {
    if (cardSession) return;
    const checkout = onlinePayment?.checkout;
    if (onlinePayment?.method === "card" && checkout?.client_secret && checkout.publishable_key) {
      setCardSession({
        clientSecret: checkout.client_secret,
        publishableKey: checkout.publishable_key,
      });
    }
  }, [onlinePayment, cardSession]);

  const onlineProviders = useMemo(
    () => (instructions?.online?.providers ?? []).filter((p) => p.online),
    [instructions],
  );
  const onlineAvailable = Boolean(instructions?.online?.online && onlineProviders.length);
  const onlineMethods = useMemo(() => {
    const items: Array<{ id: OnlinePaymentMethod; label: string }> = onlineProviders.map(
      (provider) => ({ id: provider.id, label: provider.label }),
    );
    if (instructions?.online?.card?.online) items.push({ id: "card", label: "Card" });
    return items;
  }, [onlineProviders, instructions]);
  const onlineAvailableAll = Boolean(instructions?.online?.online && onlineMethods.length);
  const onlineStatus = onlinePayment?.status;
  const onlineFinal = Boolean(
    onlineStatus &&
    (["succeeded", "failed", "cancelled"].includes(onlineStatus) ||
      (onlineStatus === "unknown" && onlinePayment?.failureCode)),
  );

  useEffect(() => {
    if (!onlinePayment || !onlineFinal) return;
    if (settledIntent.current === onlinePayment.id) return;
    settledIntent.current = onlinePayment.id;
    if (onlinePayment.status === "succeeded") {
      toast.success("Payment received — your plan is active");
    } else if (onlinePayment.status === "failed" || onlinePayment.status === "unknown") {
      toast.error(
        onlinePayment.failureReason
          ? `Payment not completed: ${humanizeProviderMessage(onlinePayment.failureReason)}`
          : "Payment failed. Check your balance and try again.",
      );
    } else {
      toast.error("Payment was cancelled.");
    }
    void queryClient.invalidateQueries({ queryKey: billingKeys.all });
  }, [onlinePayment, onlineFinal, queryClient]);

  const selectedProvider = useMemo(
    () => instructions?.providers.find((p) => p.id === provider),
    [instructions, provider],
  );

  // Mobile-money providers only appear once a merchant number is configured.
  const activeProviders = useMemo(
    () => (instructions?.providers ?? []).filter((p) => p.number.trim().length > 0),
    [instructions],
  );
  const mobileMoneyAvailable = activeProviders.length > 0;

  const usdAmountLabel = useMemo(() => {
    if (!selectedPlan) return "";
    return formatMoney(selectedPlan.amountCents ?? Math.round(selectedPlan.priceMonthly * 100));
  }, [selectedPlan]);

  const onlineAmountLabel = useMemo(() => {
    if (!onlinePlan) return "";
    return formatMoney(onlinePlan.amountCents ?? Math.round(onlinePlan.priceMonthly * 100));
  }, [onlinePlan]);

  const openRequests = manualPayments.filter(
    (p) => p.status === "pending" || p.status === "submitted",
  );

  return (
    <div>
      <PageHeader
        title="Billing"
        description={`Start with a ${DEFAULT_TRIAL.days}-day trial. Card and mobile-money terms are confirmed before any charge. Mobile money requests are reviewed before activation.`}
      />

      <section className="border-border bg-card mb-8 rounded-xl border p-5">
        <div className="flex items-start gap-3">
          <CreditCard className="text-muted-foreground mt-0.5 h-5 w-5" />
          <div className="flex-1">
            <h2 className="font-display text-lg font-semibold">Payment method</h2>
            <p className="text-muted-foreground mt-1 text-sm">
              Optional during a trial. Add a card or mobile-money number before the trial ends and
              renewal runs automatically when payment is due. Change it any time.
            </p>
            {subscription?.cardLast4 ? (
              <p className="mt-3 text-sm">
                Saved: {(subscription.cardBrand || "card").toUpperCase()} ····{" "}
                {subscription.cardLast4}
                {subscription.autoCharge ? " · auto-charge on" : ""}
                {subscription.trialEnd
                  ? ` · trial ends ${formatDate(subscription.trialEnd, "PP")}`
                  : ""}
              </p>
            ) : subscription?.paymentMethod && subscription.paymentMethod !== "none" ? (
              <p className="mt-3 text-sm">
                Saved: {subscription.paymentMethod.replaceAll("_", " ")}
                {subscription.autoCharge ? " · auto-charge on" : ""}
              </p>
            ) : null}
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="card-ref">
                  {subscription ? "Change payment method" : "Payment method reference"}
                </Label>
                <Input
                  id="card-ref"
                  value={cardRef}
                  onChange={(e) => setCardRef(e.target.value)}
                  placeholder="mtn_momo:0888123456 · orange_money:0771234567 · pm_…"
                />
                <p className="text-muted-foreground text-xs">
                  Mobile money format: mtn_momo:&lt;phone&gt; or orange_money:&lt;phone&gt;. Once
                  saved, renewal runs automatically when payment is due.
                </p>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="card-last4">Last 4 (cards)</Label>
                <Input
                  id="card-last4"
                  value={cardLast4}
                  maxLength={4}
                  onChange={(e) => setCardLast4(e.target.value.replace(/\D/g, "").slice(0, 4))}
                  placeholder="4242"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="card-brand">Brand (cards)</Label>
                <Input
                  id="card-brand"
                  value={cardBrand}
                  onChange={(e) => setCardBrand(e.target.value)}
                  placeholder="visa"
                />
              </div>
              <div className="sm:col-span-3">
                <Button
                  type="button"
                  disabled={
                    !cardRef.trim() || attachCard.isPending || updatePaymentMethod.isPending
                  }
                  onClick={() => {
                    const input = {
                      paymentMethodRef: cardRef.trim(),
                      cardLast4: cardLast4.trim(),
                      cardBrand: cardBrand.trim(),
                    };
                    if (subscription) {
                      updatePaymentMethod.mutate(input);
                    } else {
                      attachCard.mutate(input);
                    }
                  }}
                >
                  {subscription ? "Update payment method" : "Save payment method for auto-debit"}
                </Button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {mobileMoneyAvailable ? (
        <section className="border-border bg-card mb-8 rounded-xl border p-5">
          <div className="flex items-start gap-3">
            <Smartphone className="text-muted-foreground mt-0.5 h-5 w-5" />
            <div>
              <h2 className="font-display text-lg font-semibold">
                {onlineAvailable ? "Mobile money" : "Mobile money (interim)"}
              </h2>
              {onlineAvailable ? (
                <p className="text-muted-foreground mt-1 text-sm">
                  Pay instantly with MTN MoMo or Orange Money from any package below. Approve the
                  prompt on your phone and your plan activates automatically.
                </p>
              ) : (
                <>
                  <p className="text-muted-foreground mt-1 text-sm">
                    Prefer mobile money while card processors finish approval — send the exact USD
                    plan amount and submit your transaction ID for admin activation. Requests stay
                    pending until a person verifies the payment; approved payments activate the
                    plan, rejected or failed payments do not.
                  </p>
                  {instructions?.steps?.length ? (
                    <ol className="text-muted-foreground mt-3 list-decimal space-y-1 pl-5 text-sm">
                      {instructions.steps.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
                    </ol>
                  ) : null}
                </>
              )}
            </div>
          </div>
        </section>
      ) : null}

      <section className="border-border bg-card mb-8 rounded-xl border p-5">
        <h2 className="font-display text-lg font-semibold">Current plan</h2>
        {subLoading ? (
          <Skeleton className="mt-4 h-16 w-full" />
        ) : subscription ? (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-xl font-semibold">{subscription.planName}</p>
                <Badge
                  variant={
                    subscription.status === "past_due"
                      ? "warning"
                      : subscription.status === "active"
                        ? "success"
                        : "secondary"
                  }
                >
                  {subscription.status.replaceAll("_", " ")}
                </Badge>
                {subscription.status === "trialing" ? (
                  <Badge variant={subscription.isTrialExpired ? "destructive" : "secondary"}>
                    {subscription.isTrialExpired
                      ? "Trial ended"
                      : `${subscription.trialDaysLeft} day${subscription.trialDaysLeft === 1 ? "" : "s"} left`}
                  </Badge>
                ) : null}
              </div>
              <p className="text-muted-foreground mt-1 text-sm">
                {subscription.status === "trialing" && subscription.trialEnd
                  ? subscription.isTrialExpired
                    ? `Trial ended ${formatDate(subscription.trialEnd, "PP")} · choose a plan to continue`
                    : `Trial until ${formatDate(subscription.trialEnd, "PP")} · then choose a plan`
                  : subscription.status === "past_due" && subscription.gracePeriodEndsAt
                    ? `Payment past due · access continues through ${formatDate(subscription.gracePeriodEndsAt, "PP")} · update payment to keep access`
                    : `Renews ${formatDate(subscription.currentPeriodEnd, "PP")}`}
                {subscription.planInterval === "year"
                  ? " · billed yearly"
                  : subscription.planInterval === "month"
                    ? " · billed monthly"
                    : ""}
                {subscription.lastRenewalError ? ` · ${subscription.lastRenewalError}` : ""}
                {` · ${subscription.seats} seats`}
                {subscription.cancelAtPeriodEnd ? " · Cancels at period end" : ""}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                {subscription.cancelAtPeriodEnd ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={reactivateSubscription.isPending}
                    onClick={() => reactivateSubscription.mutate()}
                  >
                    Undo cancellation
                  </Button>
                ) : confirmingCancel ? (
                  <>
                    <Button
                      type="button"
                      variant="destructive"
                      size="sm"
                      disabled={cancelSubscription.isPending}
                      onClick={() =>
                        cancelSubscription.mutate(undefined, {
                          onSettled: () => setConfirmingCancel(false),
                        })
                      }
                    >
                      Confirm cancel at period end
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setConfirmingCancel(false)}
                    >
                      Keep subscription
                    </Button>
                  </>
                ) : (
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setConfirmingCancel(true)}
                  >
                    Cancel subscription
                  </Button>
                )}
              </div>
            </div>
          </div>
        ) : (
          <p className="text-muted-foreground mt-3 text-sm">
            No active subscription yet. Choose a plan to start your {DEFAULT_TRIAL.days}-day trial.
          </p>
        )}
      </section>

      <section className="mb-8">
        <h2 className="font-display mb-4 text-lg font-semibold">Packages</h2>
        {plansLoading ? (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3" aria-busy>
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-56 rounded-xl" />
            ))}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {plans.map((plan) => {
              const current = subscription?.planId === plan.id;
              return (
                <div
                  key={plan.id}
                  className={cn(
                    "border-border bg-card flex flex-col rounded-xl border p-5",
                    plan.highlighted && "border-primary",
                  )}
                >
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h3 className="font-semibold">{plan.name}</h3>
                    {plan.highlighted ? <Badge>Popular</Badge> : null}
                  </div>
                  <p className="text-2xl font-semibold tracking-tight">
                    {plan.id === "enterprise"
                      ? "Custom"
                      : formatMoney(plan.amountCents ?? Math.round(plan.priceMonthly * 100))}
                    {plan.id !== "enterprise" ? (
                      <span className="text-muted-foreground text-sm font-normal">
                        /{plan.interval === "year" ? "yr" : "mo"}
                      </span>
                    ) : null}
                  </p>
                  {plan.id !== "enterprise" ? (
                    <p className="text-muted-foreground text-sm">
                      USD only
                      {plan.interval === "year"
                        ? ` · ${formatMoney(Math.round(plan.priceMonthly * 100))}/mo equivalent · 2 months free`
                        : ""}
                    </p>
                  ) : null}
                  {plan.interval === "year" ? (
                    <p className="text-primary mt-1 text-xs font-medium">
                      Annual billing · billed once per year
                    </p>
                  ) : null}
                  <p className="text-muted-foreground mt-2 text-sm">{plan.description}</p>
                  <ul className="mt-4 flex-1 space-y-1.5 text-sm">
                    {plan.features.map((f) => (
                      <li key={f} className="text-muted-foreground">
                        · {f}
                      </li>
                    ))}
                  </ul>
                  <div className="mt-5 flex flex-col gap-2">
                    <Button
                      variant={current ? "secondary" : "default"}
                      disabled={current || plan.id === "enterprise" || checkout.isPending}
                      onClick={() => {
                        if (plan.id === "enterprise") return;
                        startTrial.mutate(plan.id);
                      }}
                    >
                      {current
                        ? "Current plan"
                        : plan.id === "enterprise"
                          ? "Contact sales"
                          : checkout.isPending
                            ? "Starting…"
                            : "Start trial"}
                    </Button>
                    {onlineAvailableAll ? (
                      <Button
                        variant="outline"
                        disabled={current || plan.id === "enterprise"}
                        onClick={() => {
                          setOnlinePlan(plan);
                          setOnlineMethod(onlineMethods[0]?.id ?? "mtn_momo");
                          setOnlinePhone("");
                          setIntentId(null);
                          setCardSession(null);
                          settledIntent.current = null;
                        }}
                      >
                        Pay now
                      </Button>
                    ) : mobileMoneyAvailable ? (
                      <Button
                        variant="outline"
                        disabled={current || plan.id === "enterprise"}
                        onClick={() => {
                          setSelectedPlan(plan);
                          if (activeProviders[0]) setProvider(activeProviders[0].id);
                          setPayerPhone("");
                          setPayerName("");
                          setTransactionId("");
                          setNotes("");
                        }}
                      >
                        Pay with mobile money
                      </Button>
                    ) : null}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <CouponRedeemCard />

      <section className="border-border bg-card mb-8 rounded-xl border p-5">
        <h2 className="font-display mb-4 text-lg font-semibold">Payment requests</h2>
        {openRequests.length === 0 && manualPayments.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            {mobileMoneyAvailable
              ? "No mobile money payment requests yet. Choose a package above to start."
              : "Mobile money is not available right now. Use card checkout above."}
          </p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Plan</TableHead>
                <TableHead>Provider</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Submitted</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {manualPayments.map((row) => (
                <TableRow key={row.id}>
                  <TableCell className="font-medium">{row.reference}</TableCell>
                  <TableCell>{row.planName}</TableCell>
                  <TableCell>{row.provider === "mtn_momo" ? "MTN MoMo" : "Orange Money"}</TableCell>
                  <TableCell>{formatMoney(row.amountCents)}</TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        row.status === "approved"
                          ? "success"
                          : row.status === "rejected"
                            ? "destructive"
                            : "secondary"
                      }
                    >
                      {row.status}
                    </Badge>
                  </TableCell>
                  <TableCell>{formatDate(row.createdAt, "PP")}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </section>

      <div className="mb-8 grid gap-6 lg:grid-cols-2">
        <section className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display text-lg font-semibold">Usage</h2>
          {usageLoading ? (
            <div className="mt-4 space-y-3" aria-busy>
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : usage.length === 0 ? (
            <p className="text-muted-foreground mt-3 text-sm">No usage data.</p>
          ) : (
            <ul className="mt-4 space-y-4">
              {usage.map((meter) => {
                const pct = Math.min(
                  100,
                  Math.round((meter.used / Math.max(meter.limit, 1)) * 100),
                );
                return (
                  <li key={meter.id}>
                    <div className="mb-1 flex justify-between text-sm">
                      <span className="font-medium">{meter.label}</span>
                      <span className="text-muted-foreground">
                        {meter.used.toLocaleString()} / {meter.limit.toLocaleString()} {meter.unit}
                      </span>
                    </div>
                    <div className="bg-muted h-2 overflow-hidden rounded-full">
                      <div
                        className="bg-primary h-full rounded-full transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display text-lg font-semibold">Invoices</h2>
          {invoicesLoading ? (
            <Skeleton className="mt-4 h-24 w-full" />
          ) : invoices.length === 0 ? (
            <EmptyState
              icon={CreditCard}
              title="No invoices"
              description="Approved mobile money payments will appear here."
              className="py-8"
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Number</TableHead>
                  <TableHead>Receipt</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Payment</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Copies</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {invoices.slice(0, 5).map((invoice) => (
                  <TableRow key={invoice.id}>
                    <TableCell className="font-medium">{invoice.number}</TableCell>
                    <TableCell>{invoice.receiptNumber || "—"}</TableCell>
                    <TableCell>
                      {invoice.currency} {invoice.amount.toFixed(2)}
                    </TableCell>
                    <TableCell>
                      <span className="capitalize">
                        {(invoice.paymentProvider || "—").replaceAll("_", " ")}
                      </span>
                      {invoice.paymentReference ? (
                        <span className="text-muted-foreground block text-xs">
                          {invoice.paymentReference}
                        </span>
                      ) : null}
                    </TableCell>
                    <TableCell>
                      <Badge variant={invoice.status === "paid" ? "success" : "secondary"}>
                        {invoice.status}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void openInvoiceDocument(invoice.id, "invoice")}
                        >
                          Preview invoice
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void openInvoiceDocument(invoice.id, "receipt")}
                        >
                          Preview receipt
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => void openInvoiceDocument(invoice.id, "invoice", true)}
                        >
                          Download invoice
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => void openInvoiceDocument(invoice.id, "receipt", true)}
                        >
                          Download receipt
                        </Button>
                      </div>
                      {invoice.emailedTo ? (
                        <span className="text-muted-foreground mt-1 block text-xs">
                          Emailed to {invoice.emailedTo}
                        </span>
                      ) : null}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </section>
      </div>

      <Dialog open={Boolean(selectedPlan)} onOpenChange={(open) => !open && setSelectedPlan(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Pay for {selectedPlan?.name}</DialogTitle>
            <DialogDescription>
              Send the USD amount via mobile money, then submit your transaction details for admin
              approval.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <p className="text-muted-foreground text-sm">
              Amount due: <strong>{usdAmountLabel}</strong> USD.
            </p>
            <div className="flex gap-2">
              {activeProviders.map((option) => (
                <Button
                  key={option.id}
                  type="button"
                  size="sm"
                  variant={provider === option.id ? "default" : "outline"}
                  onClick={() => setProvider(option.id)}
                >
                  {option.name}
                </Button>
              ))}
            </div>
            <div className="border-border bg-muted/40 rounded-lg border p-3 text-sm">
              <p>
                <span className="text-muted-foreground">Merchant:</span>{" "}
                {selectedProvider?.accountName || "Novixa"}
              </p>
              <p>
                <span className="text-muted-foreground">Number:</span>{" "}
                {selectedProvider?.number || "Set MTN_MOMO_NUMBER / ORANGE_MONEY_NUMBER in Render"}
              </p>
              <p className="mt-2">
                <span className="text-muted-foreground">Use this as the transfer note:</span> your
                payment reference will be generated on submit.
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="payer-phone">Payer phone</Label>
                <Input
                  id="payer-phone"
                  value={payerPhone}
                  onChange={(e) => setPayerPhone(e.target.value)}
                  placeholder="6XXXXXXXX"
                />
              </div>
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="payer-name">Payer name</Label>
                <Input
                  id="payer-name"
                  value={payerName}
                  onChange={(e) => setPayerName(e.target.value)}
                />
              </div>
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="txn-id">Transaction ID</Label>
                <Input
                  id="txn-id"
                  value={transactionId}
                  onChange={(e) => setTransactionId(e.target.value)}
                  placeholder="MoMo / Orange receipt ID"
                />
              </div>
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="notes">Notes (optional)</Label>
                <Input id="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setSelectedPlan(null)}>
              Cancel
            </Button>
            <Button
              type="button"
              disabled={
                !selectedPlan ||
                !payerPhone.trim() ||
                !transactionId.trim() ||
                createPayment.isPending
              }
              onClick={() => {
                if (!selectedPlan) return;
                createPayment.mutate(
                  {
                    planId: selectedPlan.id,
                    provider,
                    payerPhone: payerPhone.trim(),
                    payerName: payerName.trim(),
                    transactionId: transactionId.trim(),
                    notes: notes.trim(),
                  },
                  { onSuccess: () => setSelectedPlan(null) },
                );
              }}
            >
              Submit for approval
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(onlinePlan)}
        onOpenChange={(open) => {
          if (!open) {
            setOnlinePlan(null);
            setIntentId(null);
            setCardSession(null);
          }
        }}
      >
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Pay Novixa AI for {onlinePlan?.name}</DialogTitle>
            <DialogDescription>
              {onlineStatus === "succeeded"
                ? "Payment received. Your plan is active."
                : "You are paying Novixa AI. Payments are processed securely by WinAggregator (WINLIB)."}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <p className="text-muted-foreground text-sm">
              Amount due to <strong className="text-foreground">Novixa AI</strong>:{" "}
              <strong>{onlineAmountLabel}</strong> USD
            </p>

            {!onlinePayment ? (
              <>
                <div className="flex flex-wrap gap-2">
                  {onlineMethods.map((option) => (
                    <Button
                      key={option.id}
                      type="button"
                      size="sm"
                      variant={onlineMethod === option.id ? "default" : "outline"}
                      onClick={() => setOnlineMethod(option.id)}
                    >
                      {option.label}
                    </Button>
                  ))}
                </div>
                {onlineMethod === "card" ? (
                  <p className="text-muted-foreground text-sm">
                    Card payments are in USD. You will enter your card on a secure Stripe form in
                    the next step.
                  </p>
                ) : (
                  <div className="space-y-2">
                    <Label htmlFor="online-phone">Mobile money phone</Label>
                    <Input
                      id="online-phone"
                      value={onlinePhone}
                      onChange={(e) => setOnlinePhone(e.target.value)}
                      placeholder={onlineMethod === "orange_money" ? "077xxxxxxx" : "088xxxxxxx"}
                      inputMode="tel"
                    />
                    <p className="text-muted-foreground text-xs">
                      Use the number that will receive the payment prompt. The exact amount is
                      charged in USD.
                    </p>
                  </div>
                )}
              </>
            ) : (
              <div className="border-border rounded-lg border p-4" aria-live="polite">
                <div className="flex items-center gap-2">
                  {onlineStatus === "succeeded" ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-600" aria-hidden />
                  ) : onlineFinal ? (
                    <XCircle className="text-destructive h-5 w-5" aria-hidden />
                  ) : (
                    <Loader2 className="text-primary h-5 w-5 animate-spin" aria-hidden />
                  )}
                  <p className="font-medium">{onlineStatusLabel(onlineStatus)}</p>
                  <Badge variant="secondary" className="ml-auto">
                    {onlinePayment.method.replaceAll("_", " ")}
                  </Badge>
                </div>
                <dl className="text-muted-foreground mt-3 grid gap-1.5 text-sm">
                  <div className="flex items-center justify-between gap-3">
                    <dt>Reference</dt>
                    <dd className="text-foreground font-mono text-xs">{onlinePayment.reference}</dd>
                  </div>
                  <div className="flex items-center justify-between gap-3">
                    <dt>Amount</dt>
                    <dd className="text-foreground">
                      {formatMoney(onlinePayment.amountCents)} {onlinePayment.currency}
                    </dd>
                  </div>
                  {onlinePayment.method !== "card" ? (
                    <div className="flex items-center justify-between gap-3">
                      <dt>Phone</dt>
                      <dd className="text-foreground">{onlinePhone}</dd>
                    </div>
                  ) : null}
                </dl>
                {onlinePayment.failureReason && onlineStatus !== "succeeded" ? (
                  <div className="mt-3 rounded-md border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                    <p className="font-semibold">The payment was not completed.</p>
                    <p className="mt-0.5">{humanizeProviderMessage(onlinePayment.failureReason)}</p>
                  </div>
                ) : null}
                {onlinePayment.method === "card" && onlineStatus !== "succeeded" ? (
                  <div className="mt-4">
                    {cardSession ? (
                      <CardPaymentForm
                        publishableKey={cardSession.publishableKey}
                        clientSecret={cardSession.clientSecret}
                        onConfirmed={() => {
                          if (intentId) {
                            void queryClient.invalidateQueries({
                              queryKey: billingKeys.onlinePayment(intentId),
                            });
                          }
                        }}
                      />
                    ) : (
                      <p className="text-muted-foreground flex items-center gap-2 text-xs">
                        <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
                        Preparing the secure card form…
                      </p>
                    )}
                  </div>
                ) : null}
                {!onlineFinal && onlinePayment.method !== "card" ? (
                  <p className="text-muted-foreground mt-3 text-xs">
                    Keep this open and approve the prompt on your phone. It can take up to a minute.
                  </p>
                ) : null}
                {onlineStatus === "succeeded" && onlinePayment.invoiceId ? (
                  <p className="text-muted-foreground mt-3 text-xs">
                    Your invoice and receipt are now available in the Invoices table.
                  </p>
                ) : null}
                {onlineFinal && onlineStatus !== "succeeded" ? (
                  <Button
                    type="button"
                    variant="outline"
                    className="mt-3 w-full"
                    onClick={() => {
                      settledIntent.current = null;
                      setCardSession(null);
                      setIntentId(null);
                    }}
                  >
                    Try again
                  </Button>
                ) : null}
              </div>
            )}
          </div>
          <DialogFooter>
            {onlineStatus === "succeeded" ? (
              <Button
                type="button"
                onClick={() => {
                  setOnlinePlan(null);
                  setIntentId(null);
                }}
              >
                Done
              </Button>
            ) : (
              <>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setOnlinePlan(null);
                    setIntentId(null);
                  }}
                >
                  Cancel
                </Button>
                {!onlinePayment ? (
                  <Button
                    type="button"
                    disabled={
                      !onlinePlan ||
                      (onlineMethod !== "card" && !onlinePhone.trim()) ||
                      initiateOnline.isPending
                    }
                    onClick={() => {
                      if (!onlinePlan) return;
                      initiateOnline.mutate(
                        {
                          planId: onlinePlan.id,
                          method: onlineMethod,
                          phone: onlineMethod === "card" ? "" : onlinePhone.trim(),
                        },
                        { onSuccess: (intent) => setIntentId(intent.id) },
                      );
                    }}
                  >
                    {initiateOnline.isPending
                      ? "Starting…"
                      : onlineMethod === "card"
                        ? "Continue to card payment"
                        : "Send payment prompt"}
                  </Button>
                ) : null}
              </>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
