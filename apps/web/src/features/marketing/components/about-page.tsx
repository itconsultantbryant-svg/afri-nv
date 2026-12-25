import Link from "next/link";
import {
  ArrowRight,
  Code2,
  Download,
  FileSpreadsheet,
  Globe2,
  HeartHandshake,
  KeyRound,
  Rocket,
  ShieldCheck,
} from "lucide-react";
import { MarketingHeader } from "@/components/marketing/site-header";
import { Footer } from "@/components/layout/footer";
import { FOUNDER, NOVIXA_SERVICES, PRODUCT_PILLARS } from "@/config/services";
import { siteConfig } from "@/config/site";
import { ROUTES } from "@/lib/constants";

const guardrails = [
  { label: "Permission scopes", icon: KeyRound },
  { label: "Exportable records", icon: Download },
  { label: "CSV/PDF import", icon: FileSpreadsheet },
] as const;

const values = [
  {
    title: "Practical over performative",
    body: "The product should remove work from your week, not add another dashboard to check.",
    icon: Rocket,
  },
  {
    title: "Clear terms",
    body: "Prices in USD, trial terms before charges, and no surprise auto-renewals hidden in fine print.",
    icon: ShieldCheck,
  },
  {
    title: "Local context",
    body: "Built in Liberia with awareness of local payment rails, bandwidth constraints, and real operating conditions.",
    icon: Globe2,
  },
  {
    title: "Human support",
    body: "Assisted setup and support are available for teams that want a person to help them get started.",
    icon: HeartHandshake,
  },
] as const;

export function AboutPage() {
  return (
    <div className="novixa-public bg-background text-foreground min-h-screen">
      <MarketingHeader />

      <main id="main-content">
        <section className="border-border/70 relative overflow-hidden border-b">
          <div
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_65%_55%_at_20%_-10%,rgba(129,140,248,0.3),transparent_60%),radial-gradient(ellipse_50%_45%_at_90%_0%,rgba(196,181,253,0.3),transparent_55%)]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-24">
            <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">
              About {siteConfig.name}
            </p>
            <h1 className="text-foreground mt-4 max-w-4xl text-balance text-4xl font-semibold tracking-[-0.035em] sm:text-5xl md:text-6xl">
              An AI business operating system built for real operators.
            </h1>
            <p className="text-muted-foreground mt-6 max-w-2xl text-lg leading-relaxed">
              Novixa exists so founders and small teams can run assistants, automations, knowledge,
              CRM, and customer conversations without stitching ten tools together.
            </p>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <div className="grid gap-12 lg:grid-cols-[1.15fr_0.85fr] lg:gap-16">
            <div>
              <h2 className="text-foreground text-2xl font-semibold tracking-tight sm:text-3xl">
                What we build
              </h2>
              <div className="text-muted-foreground mt-4 space-y-4 text-base leading-relaxed">
                <p>
                  Novixa is designed for businesses that want AI that ships work — not demos. Teams
                  use Novixa to connect their customer channels, draft grounded proposals and
                  emails, publish workflows that wait for human approval, and keep an audit trail of
                  every sensitive action.
                </p>
                <p>
                  Subscription billing is built for local markets, with card checkout and — when
                  configured — MTN Mobile Money and Orange Money requests that a person reviews
                  before activation. Novixa subscription payments are separate from any client
                  invoices a business sends outside the platform.
                </p>
                <p>
                  The product is intentionally modular. Start with the assistant or a single
                  workflow, then add CRM, support, and marketing when the team is ready.
                </p>
              </div>

              <div className="mt-7 space-y-3">
                {PRODUCT_PILLARS.map((pillar) => {
                  const Icon = pillar.icon;
                  return (
                    <div
                      key={pillar.id}
                      className="border-border bg-card flex items-start gap-3 rounded-2xl border p-4"
                    >
                      <span className="bg-accent text-primary flex h-9 w-9 shrink-0 items-center justify-center rounded-xl">
                        <Icon className="h-4 w-4" aria-hidden />
                      </span>
                      <div>
                        <h3 className="text-foreground text-sm font-semibold">{pillar.title}</h3>
                        <p className="text-muted-foreground mt-0.5 text-sm leading-relaxed">
                          {pillar.summary}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="mt-5">
                <p className="text-muted-foreground text-xs font-semibold uppercase tracking-[0.16em]">
                  Also in the workspace
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {NOVIXA_SERVICES.slice(0, 6).map((service) => (
                    <span
                      key={service.id}
                      className="border-border bg-card text-foreground rounded-full border px-3 py-1.5 text-xs font-medium"
                    >
                      {service.title}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-5 flex flex-wrap gap-2">
                {guardrails.map((item) => {
                  const Icon = item.icon;
                  return (
                    <span
                      key={item.label}
                      className="border-border bg-card text-foreground inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium"
                    >
                      <Icon className="text-primary h-3.5 w-3.5" aria-hidden />
                      {item.label}
                    </span>
                  );
                })}
              </div>
              <Link
                href="/security-and-data"
                className="text-primary hover:text-primary focus-visible:ring-primary mt-4 inline-flex items-center gap-2 rounded-full text-sm font-semibold underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                <ShieldCheck className="h-4 w-4" aria-hidden />
                Read the Security &amp; Data note
              </Link>
            </div>

            <aside className="border-border from-accent via-card to-card rounded-[1.75rem] border bg-gradient-to-br p-7 sm:p-8">
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.18em]">
                Leadership
              </p>
              <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight">
                {FOUNDER.name}
              </h2>
              <p className="text-muted-foreground mt-1 text-sm font-medium">
                {FOUNDER.role} · {FOUNDER.title}
              </p>
              <div className="text-muted-foreground mt-6 space-y-4 text-sm leading-relaxed">
                {FOUNDER.bio.map((paragraph) => (
                  <p key={paragraph.slice(0, 24)}>{paragraph}</p>
                ))}
              </div>
              <div className="mt-7 flex flex-wrap gap-2">
                <span className="border-border bg-card text-foreground inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium">
                  <Code2 className="text-primary h-3.5 w-3.5" aria-hidden />
                  Developer
                </span>
                <span className="border-border bg-card text-foreground inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium">
                  <Rocket className="text-primary h-3.5 w-3.5" aria-hidden />
                  TechPreneur
                </span>
                <span className="border-border bg-card text-foreground inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium">
                  <Globe2 className="text-primary h-3.5 w-3.5" aria-hidden />
                  Liberia
                </span>
              </div>
            </aside>
          </div>
        </section>

        <section className="border-border/70 bg-muted/70 border-y py-16 sm:py-20">
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <h2 className="text-foreground text-2xl font-semibold tracking-tight sm:text-3xl">
              How we work
            </h2>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {values.map((value) => {
                const Icon = value.icon;
                return (
                  <div key={value.title} className="border-border bg-card rounded-3xl border p-5">
                    <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-900 text-white">
                      <Icon className="h-4 w-4" aria-hidden />
                    </span>
                    <h3 className="text-foreground mt-4 text-sm font-semibold">{value.title}</h3>
                    <p className="text-muted-foreground mt-2 text-sm leading-relaxed">
                      {value.body}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-16 sm:px-8 sm:py-20">
          <div className="flex flex-col items-start justify-between gap-8 rounded-[2rem] bg-slate-950 p-7 text-white sm:p-10 md:flex-row md:items-center">
            <div className="max-w-xl">
              <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">
                Build with Novixa
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-300">
                Create a workspace, explore the product with sample data, and choose a plan when you
                are ready. Prefer a guided start? Request assisted setup.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href={ROUTES.register}
                className="inline-flex h-11 items-center justify-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-slate-950 transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-950 focus-visible:ring-offset-2"
              >
                Start free trial
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
              <Link
                href="/#setup"
                className="inline-flex h-11 items-center justify-center rounded-full border border-white/30 px-5 text-sm font-semibold text-white transition hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-950 focus-visible:ring-offset-2"
              >
                Request setup
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
