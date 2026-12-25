import type { Metadata } from "next";
import Link from "next/link";
import { Check, ShieldCheck, Sparkles } from "lucide-react";
import { AuthCard } from "@/features/auth/components/auth-card";
import { RegisterForm } from "@/features/auth/components/register-form";
import { ALL_PUBLIC_PLANS, DEFAULT_TRIAL, findPublicPlan, formatPlanPrice } from "@/config/plans";
import { ROUTES } from "@/lib/constants";

export const metadata: Metadata = {
  title: "Create account",
  description: `Create your Novixa account and start a ${DEFAULT_TRIAL.days}-day trial.`,
};

type PageProps = {
  searchParams: Promise<{ plan?: string; next?: string }>;
};

export default async function RegisterPage({ searchParams }: PageProps) {
  const { plan: planCode, next } = await searchParams;
  const plan = findPublicPlan(planCode);

  return (
    <div className="grid items-start gap-8 lg:grid-cols-[0.9fr_1.1fr] lg:gap-12">
      <section className="border-border from-accent via-card to-card rounded-3xl border bg-gradient-to-br p-7 sm:p-9">
        <p className="text-primary text-xs font-semibold uppercase tracking-[0.18em]">
          {plan ? `${plan.name} plan` : "Start free"}
        </p>
        <p className="text-foreground mt-3 text-3xl font-semibold tracking-tight">
          {plan ? `Set up your ${plan.name} workspace.` : "Set up your Novixa workspace."}
        </p>
        <p className="text-muted-foreground mt-3 text-sm leading-relaxed">
          {plan
            ? plan.tagline
            : "Pick a plan after you create your account. You can change or cancel before you are charged."}
        </p>

        {plan ? (
          <>
            <p className="text-foreground mt-6 flex items-baseline gap-1.5">
              <span className="text-4xl font-bold tracking-tight">
                {formatPlanPrice(plan.amountCents)}
              </span>
              <span className="text-muted-foreground text-sm">/ {plan.interval === "year" ? "year" : "month"}</span>
            </p>
            <ul className="text-foreground mt-5 space-y-2.5 text-sm">
              {plan.features.map((feature) => (
                <li key={feature} className="flex items-start gap-2">
                  <Check className="text-primary mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                  <span>{feature}</span>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <ul className="text-foreground mt-5 space-y-2.5 text-sm">
            {ALL_PUBLIC_PLANS.map((item) => (
              <li key={item.code} className="flex items-start gap-2">
                <Check className="text-primary mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                <span>
                  <strong className="text-foreground font-medium">{item.name}</strong> —{" "}
                  {formatPlanPrice(item.amountCents)}/{item.interval === "year" ? "yr" : "mo"}
                </span>
              </li>
            ))}
          </ul>
        )}

        <div className="border-border text-muted-foreground mt-7 space-y-3 border-t pt-5 text-xs">
          <p className="flex items-start gap-2">
            <Sparkles className="text-primary mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            {DEFAULT_TRIAL.days}-day trial. We confirm the exact price, renewal date, and payment
            method before any charge.
          </p>
          <p className="flex items-start gap-2">
            <ShieldCheck className="text-primary mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            Your workspace data stays private. Cancel before renewal from Billing at any time.
          </p>
        </div>

        <p className="text-muted-foreground mt-6 text-xs">
          Not ready?{" "}
          <Link href="/pricing" className="text-primary font-medium hover:underline">
            Compare plans
          </Link>{" "}
          or{" "}
          <Link href="/#setup" className="text-primary font-medium hover:underline">
            request assisted setup
          </Link>
          .
        </p>
      </section>

      <AuthCard className="mx-0 max-w-none">
        <div className="space-y-6">
          <div className="space-y-2">
            <h1 className="font-display text-2xl font-semibold tracking-tight">
              Create your account
            </h1>
            <p className="text-muted-foreground text-sm">
              Start operating with Novixa in minutes. Already have an account?{" "}
              <Link
                href={next ? `${ROUTES.login}?next=${encodeURIComponent(next)}` : ROUTES.login}
                className="text-primary font-medium hover:underline"
              >
                Sign in
              </Link>
            </p>
          </div>
          <RegisterForm plan={plan} next={next} />
        </div>
      </AuthCard>
    </div>
  );
}
