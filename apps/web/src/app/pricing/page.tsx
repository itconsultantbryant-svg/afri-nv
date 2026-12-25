import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check, CreditCard, Info, ReceiptText, Smartphone } from "lucide-react";
import { MarketingHeader } from "@/components/marketing/site-header";
import { Footer } from "@/components/layout/footer";
import { PricingSection } from "@/features/marketing/components/pricing-section";
import { DEFAULT_TRIAL } from "@/config/plans";
import { siteConfig } from "@/config/site";

export const metadata: Metadata = {
  title: "Pricing",
  description: `Novixa plans: Solo from $19/mo, Business from $49/mo, Agency from $99/mo, or save two months with annual billing (Solo $190/yr, Business $490/yr, Agency $990/yr). Start with a ${DEFAULT_TRIAL.days}-day trial. USD pricing with card and, where configured, MTN Mobile Money or Orange Money.`,
};

const billingFacts = [
  "All plan prices are listed in USD.",
  "Novixa subscription payments are separate from any client invoices you send outside Novixa.",
  "Mobile money appears only when merchant numbers are configured and active.",
  "Card details and renewal dates are confirmed before any charge.",
  "Annual plans are billed once per year and include two months free versus monthly billing.",
  "If a renewal payment fails, your workspace stays active during a short grace period while you update payment.",
];

export default function PricingPage() {
  return (
    <div className="novixa-public min-h-screen bg-background text-foreground">
      <MarketingHeader />
      <main id="main-content">
        <section className="relative overflow-hidden border-b border-border/70">
          <div
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_70%_55%_at_50%_-10%,rgba(129,140,248,0.3),transparent_60%)]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-6xl px-5 pb-8 pt-16 text-center sm:px-8 sm:pt-24">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
              {siteConfig.name} pricing
            </p>
            <h1 className="mx-auto mt-4 max-w-3xl text-balance text-4xl font-semibold tracking-[-0.035em] text-foreground sm:text-5xl">
              Pick the capacity you need. Change it as you grow.
            </h1>
            <p className="mx-auto mt-5 max-w-2xl text-balance text-base leading-relaxed text-muted-foreground">
              Solo, Business, and Agency plans all include the core workspace. The difference is
              seats, module depth, and the level of setup help you want.
            </p>
          </div>
        </section>

        <h2 className="sr-only">Plans</h2>
        <PricingSection showHeading={false} compact={false} />

        <section className="mx-auto max-w-6xl px-5 pb-16 sm:px-8">
          <div className="grid gap-4 rounded-[1.75rem] border border-border bg-muted/70 p-6 sm:grid-cols-3 sm:p-8">
            <div>
              <CreditCard className="h-5 w-5 text-primary" aria-hidden />
              <h2 className="mt-3 text-sm font-semibold text-foreground">Card payments</h2>
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                When card checkout is enabled, you confirm the card and renewal terms before the
                trial ends.
              </p>
            </div>
            <div>
              <Smartphone className="h-5 w-5 text-primary" aria-hidden />
              <h2 className="mt-3 text-sm font-semibold text-foreground">Mobile money</h2>
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                MTN Mobile Money and Orange Money requests show up only when the merchant numbers
                are active. Requests are reviewed before activation.
              </p>
            </div>
            <div>
              <ReceiptText className="h-5 w-5 text-primary" aria-hidden />
              <h2 className="mt-3 text-sm font-semibold text-foreground">
                Subscription vs client invoices
              </h2>
              <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                These plans cover your Novixa subscription only. They are not a client invoicing or
                client payment service.
              </p>
            </div>
          </div>

          <div className="mt-8 rounded-[1.75rem] border border-border bg-accent/50 p-6 sm:p-8">
            <div className="flex items-start gap-3">
              <Info className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden />
              <div>
                <h2 className="text-sm font-semibold text-foreground">Billing facts to know</h2>
                <ul className="mt-3 grid gap-2 text-sm text-foreground sm:grid-cols-2">
                  {billingFacts.map((fact) => (
                    <li key={fact} className="flex items-start gap-2">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
                      <span>{fact}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <div className="mt-10 flex flex-col items-start justify-between gap-4 rounded-[1.75rem] bg-slate-950 p-7 text-white sm:flex-row sm:items-center sm:p-9">
            <div>
              <h2 className="text-2xl font-semibold tracking-tight">Need help choosing?</h2>
              <p className="mt-1 text-sm text-slate-300">
                Request assisted setup and we will recommend the smallest plan that fits.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/#setup"
                className="inline-flex h-11 items-center justify-center rounded-full bg-white px-5 text-sm font-semibold text-slate-950 transition hover:bg-slate-100"
              >
                Request setup
              </Link>
              <Link
                href="/register"
                className="inline-flex h-11 items-center justify-center gap-2 rounded-full border border-white/25 px-5 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                Start free trial
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
