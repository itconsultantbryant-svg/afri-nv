"use client";

import { BadgeCheck, CreditCard, Smartphone } from "lucide-react";
import { PlanCard } from "@/features/marketing/components/plan-card";
import {
  enabledPaymentLabels,
  resolvePlans,
  resolveTrial,
  usePublicCatalog,
} from "@/features/marketing/hooks/use-public-catalog";

type PricingSectionProps = {
  id?: string;
  showHeading?: boolean;
  compact?: boolean;
};

export function PricingSection({
  id = "pricing",
  showHeading = true,
  compact = false,
}: PricingSectionProps) {
  const { data: catalog } = usePublicCatalog();
  const plans = resolvePlans(catalog);
  const trial = resolveTrial(catalog);
  const paymentLabels = enabledPaymentLabels(catalog);

  return (
    <section id={id} className="scroll-mt-24 py-16 sm:py-24">
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        {showHeading ? (
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">Pricing</p>
            <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
              Simple plans. Serious capacity.
            </h2>
            <p className="text-muted-foreground mt-4 text-balance text-base leading-relaxed">
              Every plan starts with a {trial.days}-day trial, then continues on the plan you
              choose. Prices are in USD and billed monthly.
              {trial.verified && trial.noCard
                ? " No card required to start."
                : " Payment details and renewal terms are confirmed before any charge."}
            </p>
          </div>
        ) : null}

        <div className={`mt-10 grid gap-5 ${compact ? "sm:grid-cols-3" : "lg:grid-cols-3"}`}>
          {plans.map((plan) => (
            <PlanCard key={plan.code} plan={plan} trial={trial} compact={compact} />
          ))}
        </div>

        <div className="text-muted-foreground mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-3 text-xs">
          <span className="inline-flex items-center gap-1.5">
            <BadgeCheck className="text-primary h-3.5 w-3.5" aria-hidden />
            Cancel before renewal
          </span>
          {paymentLabels.length > 0 ? (
            <span className="inline-flex items-center gap-1.5">
              {paymentLabels.some((label) => /card/i.test(label)) ? (
                <CreditCard className="text-primary h-3.5 w-3.5" aria-hidden />
              ) : (
                <Smartphone className="text-primary h-3.5 w-3.5" aria-hidden />
              )}
              Pay with {paymentLabels.join(" · ")}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5">
              <CreditCard className="text-primary h-3.5 w-3.5" aria-hidden />
              Payment options are confirmed at checkout
            </span>
          )}
          <span>Prices exclude applicable taxes</span>
        </div>
      </div>
    </section>
  );
}
