"use client";

import { useEffect } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Bot,
  Check,
  CreditCard,
  GitBranch,
  Layers,
  LifeBuoy,
  Megaphone,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Users,
  Zap,
} from "lucide-react";
import { Footer } from "@/components/layout/footer";
import { MarketingHeader } from "@/components/marketing/site-header";
import { PricingSection } from "@/features/marketing/components/pricing-section";
import { SetupRequestForm } from "@/features/marketing/components/setup-request-form";
import { resolveTrial, usePublicCatalog } from "@/features/marketing/hooks/use-public-catalog";
import { trackPublicEvent } from "@/lib/public-analytics";
import { ROUTES } from "@/lib/constants";

const InteractiveDemo = dynamic(
  () =>
    import("@/features/marketing/components/interactive-demo").then((mod) => mod.InteractiveDemo),
  {
    loading: () => (
      <div className="h-[26rem] animate-pulse rounded-[2rem] border border-border bg-muted" />
    ),
  },
);

const features = [
  {
    title: "AI Assistant",
    summary:
      "Ask questions, draft replies, and get guided next steps from an assistant that understands your workspace.",
    icon: Sparkles,
    highlight: "Chat",
  },
  {
    title: "Workflow Studio",
    summary:
      "Design visual workflows with triggers, conditions, and AI actions, then publish them when you are ready.",
    icon: GitBranch,
    highlight: "Automate",
  },
  {
    title: "Knowledge base",
    summary:
      "Upload policies, SOPs, and service docs so answers stay grounded in how your business actually works.",
    icon: BookOpen,
  },
  {
    title: "CRM",
    summary:
      "Track leads, conversations, and next actions in one pipeline your team can trust and share.",
    icon: Users,
  },
  {
    title: "Support inbox",
    summary:
      "Triage customer conversations, keep response quality high, and hand work between teammates cleanly.",
    icon: LifeBuoy,
  },
  {
    title: "Marketing Studio",
    summary:
      "Draft campaigns and content that match your brand voice, with approval before anything is published.",
    icon: Megaphone,
  },
] as const;

const steps = [
  {
    title: "Tell Novixa about your business",
    body: "Create a workspace, add your services, and optionally import existing contacts or documents.",
  },
  {
    title: "Ground the AI in your knowledge",
    body: "Upload the policies and playbooks your team already uses so answers reflect your real process.",
  },
  {
    title: "Turn repeat work into workflows",
    body: "Start with a simple trigger and a review step. Pause or change any workflow at any time.",
  },
  {
    title: "Run the week from one place",
    body: "Keep the assistant, pipeline, inbox, and follow-ups together instead of stitching tools together.",
  },
] as const;

const faqs = (trialDays: number) =>
  [
    {
      question: "Is there a free trial?",
      answer: `Yes. Every plan starts with a ${trialDays}-day trial. The exact card requirement, price, and renewal date are confirmed on the plan and again before any charge.`,
    },
    {
      question: "Can I pay with mobile money?",
      answer:
        "MTN Mobile Money and Orange Money appear only when the merchant numbers are configured and active. Card availability is shown at checkout. All plan prices are in USD.",
    },
    {
      question: "Does Novixa pay my clients or send client invoices?",
      answer:
        "Not today. Novixa bills your Novixa subscription. Client invoicing and client payments are a separate workflow and are not implied by this pricing page.",
    },
    {
      question: "Will the AI send messages without me?",
      answer:
        "No. Workflows include review and approval steps. Nothing is published, sent, or charged without the permissions you configure.",
    },
    {
      question: "Can I cancel before I am charged?",
      answer:
        "Yes. Cancel before the trial or renewal date from Billing. Access continues until the end of the period already paid for, where applicable.",
    },
  ] as const;

export function LandingPage() {
  const { data: catalog } = usePublicCatalog();
  const trial = resolveTrial(catalog);

  useEffect(() => {
    trackPublicEvent("page_view", { source: "homepage" });
  }, []);

  return (
    <div className="novixa-public min-h-screen bg-background text-foreground">
      <MarketingHeader />

      <main id="main-content">
        {/* Hero */}
        <section className="relative overflow-hidden">
          <div
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_70%_60%_at_15%_-10%,rgba(129,140,248,0.32),transparent_60%),radial-gradient(ellipse_55%_50%_at_85%_0%,rgba(196,181,253,0.35),transparent_55%)]"
            aria-hidden
          />
          <div
            className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(15,23,42,0.045)_1px,transparent_1px),linear-gradient(to_bottom,rgba(15,23,42,0.045)_1px,transparent_1px)] bg-[size:56px_56px] [mask-image:radial-gradient(ellipse_65%_55%_at_50%_10%,black,transparent)]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-6xl px-5 pb-16 pt-16 sm:px-8 sm:pb-20 sm:pt-24">
            <div className="mx-auto max-w-3xl text-center">
              <span className="inline-flex items-center gap-2 rounded-full border border-primary/80 bg-card/80 px-3.5 py-1.5 text-xs font-medium text-primary shadow-sm backdrop-blur">
                <Sparkles className="h-3.5 w-3.5" aria-hidden />
                AI business operating system · {trial.days}-day trial
              </span>
              <h1 className="mt-6 text-balance text-5xl font-semibold tracking-[-0.04em] text-foreground sm:text-6xl md:text-7xl">
                Run your business with AI that does the work.
              </h1>
              <p className="mx-auto mt-6 max-w-2xl text-balance text-base leading-relaxed text-muted-foreground sm:text-lg">
                Novixa brings the assistant, workflows, company knowledge, CRM, and customer
                conversations into one calm workspace — with clear USD pricing and local payment
                options where available.
              </p>
              <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link
                  href={ROUTES.register}
                  className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-indigo-600 px-6 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
                >
                  Start free trial
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </Link>
                <Link
                  href="/#how-it-works"
                  className="inline-flex h-12 items-center justify-center gap-2 rounded-full border border-border bg-card/80 px-6 text-sm font-semibold text-foreground backdrop-blur transition hover:bg-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
                >
                  See how it works
                </Link>
              </div>
              <p className="mt-4 text-xs text-muted-foreground">
                No setup call required · Cancel before renewal · Prices in USD
              </p>
            </div>

            <WorkspacePreview />
          </div>
        </section>

        {/* Modules */}
        <section
          id="product"
          className="scroll-mt-24 border-y border-border/70 bg-muted/60 py-16 sm:py-24"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="grid gap-8 lg:grid-cols-[0.9fr_1.4fr] lg:items-end">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
                  One workspace
                </p>
                <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                  The modules your team already needs.
                </h2>
              </div>
              <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
                Start with one module, then add the rest without changing tools or losing context.
                Every module shares the same workspace, permissions, and knowledge base.
              </p>
            </div>

            <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <article
                    key={feature.title}
                    className="group rounded-3xl border border-border/80 bg-card p-6 transition hover:-translate-y-0.5 hover:border-primary hover:shadow-[0_18px_50px_-30px_rgba(79,70,229,0.45)] motion-reduce:transition-none"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-accent text-primary">
                        <Icon className="h-5 w-5" aria-hidden />
                      </span>
                      {"highlight" in feature && feature.highlight ? (
                        <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-semibold text-muted-foreground">
                          {feature.highlight}
                        </span>
                      ) : null}
                    </div>
                    <h3 className="mt-5 text-lg font-semibold tracking-tight text-foreground">
                      {feature.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{feature.summary}</p>
                  </article>
                );
              })}
            </div>

            <div className="mt-6 grid gap-3 rounded-3xl border border-border bg-gradient-to-br from-accent to-card p-5 text-sm text-foreground sm:grid-cols-3">
              <p className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-primary" aria-hidden />
                Workspace-scoped permissions
              </p>
              <p className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-primary" aria-hidden />
                Shared knowledge and context
              </p>
              <p className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-primary" aria-hidden />
                Automations you can pause
              </p>
            </div>
          </div>
        </section>

        {/* How it works + demo */}
        <section id="how-it-works" className="scroll-mt-24 py-16 sm:py-24">
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
                How it works
              </p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                From scattered work to a calmer week.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-muted-foreground">
                Four steps, no migration marathon. Try the simulated demo below — it runs entirely
                in your browser with sample data.
              </p>
            </div>

            <ol className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((step, index) => (
                <li
                  key={step.title}
                  className="rounded-3xl border border-border/80 bg-card p-5"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-900 text-xs font-semibold text-white">
                    {index + 1}
                  </span>
                  <h3 className="mt-4 text-sm font-semibold text-foreground">{step.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{step.body}</p>
                </li>
              ))}
            </ol>

            <div id="demo" className="mt-12 scroll-mt-24">
              <InteractiveDemo />
            </div>
          </div>
        </section>

        <PricingSection />

        {/* Assisted setup */}
        <section
          id="setup"
          className="scroll-mt-24 border-y border-border/70 bg-muted/70 py-16 sm:py-24"
        >
          <div className="mx-auto grid max-w-6xl gap-10 px-5 sm:px-8 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
            <div className="lg:sticky lg:top-24">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
                Assisted setup
              </p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Bring your team. We will help with the rest.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-muted-foreground">
                Tell us what you want to set up — importing contacts, organising knowledge,
                configuring follow-ups, or training the team. We reply with a simple plan and no
                pressure to subscribe.
              </p>
              <ul className="mt-6 space-y-3 text-sm text-foreground">
                {[
                  "A real person reviews your request",
                  "No account needed to ask",
                  "We confirm scope, timing, and any cost before work starts",
                  "Your details are used only to reply to this request",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <SetupRequestForm />
          </div>
        </section>

        {/* About + FAQ */}
        <section id="about" className="scroll-mt-24 py-16 sm:py-24">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 sm:px-8 lg:grid-cols-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-primary">
                Why Novixa
              </p>
              <h2 className="mt-3 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Practical AI for operators, not spectators.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-muted-foreground">
                Novixa is built for founders and small teams who need software to carry real work:
                follow-ups, customer replies, internal knowledge, and repeatable operations. It is
                designed in Liberia for teams that need clear pricing and payment paths that fit
                their market.
              </p>
              <p className="mt-4 text-base leading-relaxed text-muted-foreground">
                The goal is not more dashboards. It is fewer dropped balls and a team that can see
                what happens next.
              </p>
              <Link
                href={ROUTES.about}
                className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-primary hover:text-primary"
              >
                Read the full story
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
              <div className="mt-8 flex flex-wrap gap-2 text-xs text-muted-foreground">
                {["Built in Liberia", "USD pricing", "Human support", "Cancel anytime"].map(
                  (label) => (
                    <span
                      key={label}
                      className="rounded-full border border-border bg-card px-3 py-1.5"
                    >
                      {label}
                    </span>
                  ),
                )}
              </div>
            </div>

            <div id="faq" className="scroll-mt-24">
              <h2 className="text-2xl font-semibold tracking-tight text-foreground">
                Questions, answered
              </h2>
              <div className="mt-5 divide-y divide-border rounded-3xl border border-border bg-card">
                {faqs(trial.days).map((faq) => (
                  <details key={faq.question} className="group p-5">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-sm font-semibold text-foreground">
                      {faq.question}
                      <span className="text-primary transition group-open:rotate-45" aria-hidden>
                        +
                      </span>
                    </summary>
                    <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{faq.answer}</p>
                  </details>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="px-5 pb-20 sm:px-8">
          <div className="mx-auto max-w-6xl overflow-hidden rounded-[2rem] bg-slate-950 px-6 py-14 text-center text-white sm:px-12">
            <div
              className="pointer-events-none mx-auto mb-8 h-24 w-24 rounded-full bg-primary/30 blur-2xl"
              aria-hidden
            />
            <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
              Start with a trial. Keep what works.
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-balance text-sm leading-relaxed text-slate-300 sm:text-base">
              Create a workspace, try the modules with your own data, and choose a plan when you are
              ready. No long contract.
            </p>
            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link
                href={ROUTES.register}
                className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-white px-6 text-sm font-semibold text-slate-950 transition hover:bg-slate-100"
              >
                Start free trial
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
              <Link
                href="/#setup"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-full border border-white/25 px-6 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                Request assisted setup
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}

function WorkspacePreview() {
  return (
    <div className="relative mx-auto mt-14 max-w-5xl">
      <div
        className="absolute -inset-4 rounded-[2.5rem] bg-gradient-to-br from-indigo-200/50 via-violet-100/40 to-transparent blur-2xl"
        aria-hidden
      />
      <div className="relative overflow-hidden rounded-[1.75rem] border border-border/80 bg-card/95 shadow-[0_40px_120px_-50px_rgba(30,41,59,0.55)] backdrop-blur">
        <div className="flex items-center justify-between gap-3 border-b border-border bg-muted/80 px-4 py-3">
          <div className="flex items-center gap-1.5" aria-hidden>
            <span className="h-2.5 w-2.5 rounded-full bg-rose-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-amber-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-300" />
          </div>
          <span className="rounded-full border border-border bg-card px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
            Sample data · workspace preview
          </span>
          <span className="hidden text-[11px] text-muted-foreground sm:inline">app.novixa.ai</span>
        </div>

        <div className="grid lg:grid-cols-[190px_1fr]">
          <aside className="hidden border-r border-border bg-muted/50 p-4 lg:block">
            <p className="text-[10px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
              Workspace
            </p>
            <div className="mt-3 space-y-1">
              {[
                { label: "Dashboard", icon: Layers, active: true },
                { label: "Assistant", icon: MessageSquare },
                { label: "CRM", icon: Users },
                { label: "Workflows", icon: GitBranch },
                { label: "Support", icon: LifeBuoy },
                { label: "Billing", icon: CreditCard },
              ].map((item) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.label}
                    className={`flex items-center gap-2 rounded-xl px-2.5 py-2 text-xs font-medium ${
                      item.active ? "bg-card text-foreground shadow-sm" : "text-muted-foreground"
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden />
                    {item.label}
                  </div>
                );
              })}
            </div>
            <div className="mt-8 rounded-2xl border border-border bg-accent p-3">
              <Bot className="h-4 w-4 text-primary" aria-hidden />
              <p className="mt-2 text-[11px] font-medium leading-relaxed text-foreground">
                Assistant has 3 suggested follow-ups.
              </p>
            </div>
          </aside>

          <div className="p-4 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-foreground">Good morning, Alex</p>
                <p className="text-xs text-muted-foreground">Here is what needs attention this week.</p>
              </div>
              <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                Trial · 11 days left
              </span>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {[
                { label: "Active leads", value: "24", note: "+6 this week" },
                { label: "Open conversations", value: "8", note: "2 waiting on you" },
                { label: "Workflows running", value: "5", note: "All healthy" },
              ].map((metric) => (
                <div
                  key={metric.label}
                  className="rounded-2xl border border-border bg-card p-3.5"
                >
                  <p className="text-[11px] font-medium text-muted-foreground">{metric.label}</p>
                  <p className="mt-1 text-2xl font-semibold tracking-tight text-foreground">
                    {metric.value}
                  </p>
                  <p className="text-[11px] text-muted-foreground">{metric.note}</p>
                </div>
              ))}
            </div>

            <div className="mt-4 grid gap-3 md:grid-cols-[1.1fr_0.9fr]">
              <div className="rounded-2xl border border-border bg-card p-4">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold text-foreground">Pipeline</p>
                  <span className="text-[10px] text-muted-foreground">Sample data</span>
                </div>
                <div className="mt-3 space-y-2.5">
                  {[
                    { name: "Kende Logistics", stage: "Proposal sent", value: "$1,200" },
                    { name: "Monrovia Retail Co.", stage: "Follow-up due", value: "$480" },
                    { name: "Greenfield Clinic", stage: "New lead", value: "$950" },
                  ].map((row) => (
                    <div key={row.name} className="flex items-center gap-3">
                      <span className="flex h-7 w-7 items-center justify-center rounded-full bg-muted text-[10px] font-semibold text-muted-foreground">
                        {row.name.slice(0, 2).toUpperCase()}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-medium text-foreground">{row.name}</p>
                        <p className="text-[11px] text-muted-foreground">{row.stage}</p>
                      </div>
                      <span className="text-xs font-semibold text-foreground">{row.value}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-border bg-accent p-4">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-primary" aria-hidden />
                  <p className="text-xs font-semibold text-foreground">Assistant suggestion</p>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-foreground">
                  &ldquo;Send Kende Logistics the updated proposal and ask whether Friday works for
                  a kickoff call.&rdquo;
                </p>
                <div className="mt-3 flex gap-2">
                  <span className="rounded-full bg-card px-2.5 py-1 text-[10px] font-medium text-muted-foreground">
                    Draft reply
                  </span>
                  <span className="rounded-full bg-card px-2.5 py-1 text-[10px] font-medium text-muted-foreground">
                    Set reminder
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <p className="mt-3 text-center text-[11px] text-muted-foreground">
        Illustrative interface with sample data. Your workspace starts empty until you add records.
      </p>
    </div>
  );
}
