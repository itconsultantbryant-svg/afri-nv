"use client";

import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { formatPlanPrice, planSignupHref, type PublicPlan } from "@/config/plans";
import type { TrialDisplay } from "@/features/marketing/hooks/use-public-catalog";
import { trackPublicEvent } from "@/lib/public-analytics";
import { cn } from "@/lib/utils/cn";

type PlanCardProps = {
  plan: PublicPlan;
  trial: TrialDisplay;
  compact?: boolean;
};

export function PlanCard({ plan, trial, compact = false }: PlanCardProps) {
  return (
    <div
      className={cn(
        "relative flex h-full flex-col rounded-[1.75rem] border bg-card/90 p-6 shadow-[0_1px_0_rgba(15,23,42,0.04)] backdrop-blur sm:p-7",
        plan.highlighted ? "border-primary ring-4 ring-accent" : "border-border/80",
      )}
    >
      {plan.highlighted ? (
        <span className="absolute -top-3 left-6 rounded-full bg-indigo-600 px-3 py-1 text-[11px] font-semibold uppercase tracking-wide text-white shadow-sm">
          Most popular
        </span>
      ) : null}

      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-lg font-semibold tracking-tight text-foreground">{plan.name}</h3>
        <span className="text-xs font-medium text-muted-foreground">
          {plan.seats} seat{plan.seats === 1 ? "" : "s"}
        </span>
      </div>
      <p className="mt-2 min-h-10 text-sm leading-relaxed text-muted-foreground">{plan.tagline}</p>

      <p className="mt-5 flex items-baseline gap-1.5 text-foreground">
        <span className="text-4xl font-bold tracking-tight">
          {formatPlanPrice(plan.amountCents)}
        </span>
        <span className="text-sm text-muted-foreground">/ month</span>
      </p>
      <p className="mt-1 text-xs text-muted-foreground">
        USD · billed monthly · {trial.days}-day trial
        {trial.verified && trial.noCard ? " · no card required" : ""}
      </p>

      <ul className={cn("mt-6 space-y-2.5 text-sm text-foreground", compact && "mt-4")}>
        {plan.features.map((feature) => (
          <li key={feature} className="flex items-start gap-2">
            <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-accent text-primary">
              <Check className="h-3 w-3" aria-hidden />
            </span>
            <span>{feature}</span>
          </li>
        ))}
      </ul>

      <Link
        href={planSignupHref(plan.code)}
        onClick={() =>
          trackPublicEvent("plan_selected", { planCode: plan.code, source: "pricing" })
        }
        className={cn(
          "focus-visible:ring-offset-background mt-7 inline-flex h-11 items-center justify-center gap-2 rounded-full px-5 text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2",
          plan.highlighted
            ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/20 hover:bg-indigo-700"
            : "border border-border bg-card text-foreground hover:border-foreground/40 hover:bg-muted",
        )}
      >
        {plan.cta}
        <ArrowRight className="h-4 w-4" aria-hidden />
      </Link>
    </div>
  );
}
