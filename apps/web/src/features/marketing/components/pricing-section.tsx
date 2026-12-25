"use client";

import { useState } from "react";

import { BadgeCheck, Check, Clock, CreditCard, Minus, Smartphone } from "lucide-react";
import { PlanCard } from "@/features/marketing/components/plan-card";
import type { PlanInterval } from "@/config/plans";
import {
  paymentMethodAvailability,
  resolvePlans,
  resolveTrial,
  usePublicCatalog,
} from "@/features/marketing/hooks/use-public-catalog";

type PricingSectionProps = {
  id?: string;
  showHeading?: boolean;
  compact?: boolean;
};

type MatrixValue = boolean | string;

const FEATURE_MATRIX: {
  label: string;
  solo: MatrixValue;
  business: MatrixValue;
  agency: MatrixValue;
}[] = [
  {
    label: "Workspace seats",
    solo: "1 seat",
    business: "10 seats",
    agency: "25 seats",
  },
  {
    label: "AI Assistant + knowledge base",
    solo: true,
    business: true,
    agency: true,
  },
  {
    label: "Workflow Studio & automations",
    solo: true,
    business: true,
    agency: true,
  },
  {
    label: "WhatsApp Business integration",
    solo: false,
    business: true,
    agency: true,
  },
  {
    label: "CRM & client pipeline",
    solo: false,
    business: true,
    agency: true,
  },
  {
    label: "Approvals, maker-checker & audit trail",
    solo: false,
    business: true,
    agency: true,
  },
  {
    label: "Support inbox & Marketing Studio",
    solo: false,
    business: true,
    agency: true,
  },
  {
    label: "Client operations across multiple accounts",
    solo: false,
    business: false,
    agency: true,
  },
  {
    label: "Support level",
    solo: "Email support",
    business: "Priority email",
    agency: "Assisted onboarding + priority",
  },
];

function MatrixCell({ value }: { value: MatrixValue }) {
  if (typeof value === "string") {
    return <span className="text-foreground text-xs font-medium sm:text-sm">{value}</span>;
  }
  if (value) {
    return (
      <span className="text-primary inline-flex items-center justify-center">
        <Check className="h-4 w-4" aria-hidden />
        <span className="sr-only">Included</span>
      </span>
    );
  }
  return (
    <span className="text-muted-foreground inline-flex items-center justify-center">
      <Minus className="h-4 w-4" aria-hidden />
      <span className="sr-only">Not included</span>
    </span>
  );
}

export function PricingSection({
  id = "pricing",
  showHeading = true,
  compact = false,
}: PricingSectionProps) {
  const { data: catalog } = usePublicCatalog();
  const [interval, setInterval] = useState<PlanInterval>("month");
  const plans = resolvePlans(catalog, interval);
  const trial = resolveTrial(catalog);
  const paymentMethods = paymentMethodAvailability(catalog);

  return (
    <section id={id} className="scroll-mt-24 py-12 sm:py-16">
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        {showHeading ? (
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">Pricing</p>
            <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
              Simple plans. Serious capacity.
            </h2>
            <p className="text-muted-foreground mt-4 text-balance text-base leading-relaxed">
              Every plan starts with a {trial.days}-day trial, then continues on the plan you
              choose. Prices are in USD and billed monthly or yearly — annual plans include two
              months free.
              {trial.verified && trial.noCard
                ? " No card required to start."
                : " Payment details and renewal terms are confirmed before any charge."}
            </p>
          </div>
        ) : null}

        <div className="mt-8 flex justify-center">
          <div
            role="group"
            aria-label="Billing interval"
            className="border-border bg-muted/70 inline-flex rounded-full border p-1"
          >
            {(["month", "year"] as const).map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={interval === option}
                onClick={() => setInterval(option)}
                className={`focus-visible:ring-primary focus-visible:ring-offset-background rounded-full px-4 py-1.5 text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
                  interval === option
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {option === "month" ? "Monthly" : "Yearly · 2 months free"}
              </button>
            ))}
          </div>
        </div>

        <div className={`mt-8 grid gap-5 ${compact ? "sm:grid-cols-3" : "lg:grid-cols-3"}`}>
          {plans.map((plan) => (
            <PlanCard key={plan.code} plan={plan} trial={trial} compact={compact} />
          ))}
        </div>

        {/* Feature-delta matrix */}
        <div className="border-border bg-card mt-8 overflow-hidden rounded-[1.5rem] border">
          <div className="border-border border-b px-5 py-4 sm:px-6">
            <h3 className="text-foreground text-base font-semibold tracking-tight">
              What unlocks at Business ($49) and Agency ($99)
            </h3>
            <p className="text-muted-foreground mt-1 text-xs sm:text-sm">
              Solo covers one operator. Business adds WhatsApp, CRM, approvals, and team operations.
              Agency adds multi-client operations.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[38rem] border-collapse text-left text-sm">
              <thead>
                <tr className="border-border border-b">
                  <th
                    scope="col"
                    className="text-muted-foreground px-5 py-3 text-xs font-semibold uppercase tracking-wide sm:px-6"
                  >
                    Capability
                  </th>
                  <th
                    scope="col"
                    className="text-muted-foreground px-4 py-3 text-center text-xs font-semibold uppercase tracking-wide"
                  >
                    Solo · $19
                  </th>
                  <th
                    scope="col"
                    className="text-foreground px-4 py-3 text-center text-xs font-semibold uppercase tracking-wide"
                  >
                    Business · $49
                  </th>
                  <th
                    scope="col"
                    className="text-muted-foreground px-4 py-3 text-center text-xs font-semibold uppercase tracking-wide"
                  >
                    Agency · $99
                  </th>
                </tr>
              </thead>
              <tbody>
                {FEATURE_MATRIX.map((row) => (
                  <tr key={row.label} className="border-border/80 border-b last:border-b-0">
                    <th
                      scope="row"
                      className="text-foreground px-5 py-3 text-xs font-medium sm:px-6 sm:text-sm"
                    >
                      {row.label}
                    </th>
                    <td className="px-4 py-3 text-center">
                      <MatrixCell value={row.solo} />
                    </td>
                    <td className="px-4 py-3 text-center">
                      <MatrixCell value={row.business} />
                    </td>
                    <td className="px-4 py-3 text-center">
                      <MatrixCell value={row.agency} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Payment availability: explicit live vs coming soon */}
        <div className="mt-6 grid gap-3 sm:grid-cols-3" aria-label="Payment availability">
          {paymentMethods.map((method) => {
            const Icon =
              method.id === "card"
                ? CreditCard
                : method.id === "mtn_momo" || method.id === "orange_money"
                  ? Smartphone
                  : CreditCard;
            return (
              <div
                key={method.id}
                className="border-border bg-card flex items-center justify-between gap-3 rounded-2xl border px-4 py-3"
              >
                <span className="text-foreground inline-flex items-center gap-2 text-sm font-medium">
                  <Icon className="text-primary h-4 w-4" aria-hidden />
                  {method.label}
                </span>
                {method.known ? (
                  method.enabled ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 dark:bg-emerald-400/15 dark:text-emerald-200">
                      <Check className="h-3 w-3" aria-hidden />
                      Live now
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 dark:bg-slate-700/70 dark:text-slate-200">
                      <Clock className="h-3 w-3" aria-hidden />
                      Coming soon
                    </span>
                  )
                ) : (
                  <span className="text-muted-foreground text-[11px] font-medium">
                    Confirmed at checkout
                  </span>
                )}
              </div>
            );
          })}
        </div>

        <div className="text-muted-foreground mt-6 flex flex-wrap items-center justify-center gap-x-6 gap-y-3 text-xs">
          <span className="inline-flex items-center gap-1.5">
            <BadgeCheck className="text-primary h-3.5 w-3.5" aria-hidden />
            Cancel before renewal
          </span>
          <span>Prices exclude applicable taxes</span>
          <span>All charges in USD</span>
        </div>
      </div>
    </section>
  );
}
