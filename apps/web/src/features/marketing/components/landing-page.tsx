"use client";

import { Suspense, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  ArrowRight,
  BadgeCheck,
  Bot,
  Check,
  Download,
  FileSpreadsheet,
  GitBranch,
  KeyRound,
  Layers,
  ShieldCheck,
  Sparkles,
  Users,
  Wallet,
} from "lucide-react";
import { Footer } from "@/components/layout/footer";
import { MarketingHeader } from "@/components/marketing/site-header";
import { PricingSection } from "@/features/marketing/components/pricing-section";
import { SetupRequestForm } from "@/features/marketing/components/setup-request-form";
import { PRODUCT_PILLARS } from "@/config/services";
import { resolveTrial, usePublicCatalog } from "@/features/marketing/hooks/use-public-catalog";
import { trackPublicEvent } from "@/lib/public-analytics";
import { ROUTES } from "@/lib/constants";

const InteractiveDemo = dynamic(
  () =>
    import("@/features/marketing/components/interactive-demo").then((mod) => mod.InteractiveDemo),
  {
    loading: () => (
      <div className="border-border bg-muted h-[26rem] animate-pulse rounded-[2rem] border" />
    ),
  },
);

type PersonaId = "agencies" | "clinics" | "logistics";

type Persona = {
  id: PersonaId;
  label: string;
  recordName: string;
  stage: string;
  value: string;
  citation: string;
  draftedTitle: string;
  draftedBody: string;
  approvedTitle: string;
  approvedBody: string;
  auditTrail: string;
  nextStep: string;
};

const PERSONAS: Persona[] = [
  {
    id: "agencies",
    label: "Agencies",
    recordName: "Monrovia Retail Co.",
    stage: "Proposal viewed 2× · follow-up due",
    value: "$1,800",
    citation: "CRM activity · Proposal P-204 · Monrovia Retail Co.",
    draftedTitle: "AI-drafted follow-up · unsent",
    draftedBody:
      "“Hi Maya — following up on proposal P-204 ($1,800). Happy to walk through the onboarding timeline — does Thursday work for a 15-minute call?”",
    approvedTitle: "Follow-up approved by human",
    approvedBody: "Outbound message for Monrovia Retail Co. approved before sending.",
    auditTrail: "AUD-2314 · message.approved · Alex K. (Owner) · Oct 24, 10:05 UTC",
    nextStep: "Follow-up task scheduled in 3 days",
  },
  {
    id: "clinics",
    label: "Clinics",
    recordName: "Greenfield Clinic",
    stage: "New lead · intake form received",
    value: "$950",
    citation: "CRM lead L-018 · Intake form · Greenfield Clinic",
    draftedTitle: "AI-drafted intake reply · unsent",
    draftedBody:
      "“Hi Dr. Kamara — thanks for your intake request. We can start with a 20-minute scope call this week — would Tuesday at 10:00 work?”",
    approvedTitle: "Intake reply approved by human",
    approvedBody: "Reply to Greenfield Clinic approved before sending.",
    auditTrail: "AUD-2298 · message.approved · Alex K. (Owner) · Oct 24, 09:55 UTC",
    nextStep: "Scope call task due tomorrow",
  },
  {
    id: "logistics",
    label: "Logistics",
    recordName: "Kende Logistics",
    stage: "Proposal sent · kickoff pending",
    value: "$1,200",
    citation: "Proposal P-198 · CRM record · Kende Logistics",
    draftedTitle: "AI-drafted proposal update · unsent",
    draftedBody:
      "“Hi Kende team — sharing the updated proposal ($1,200) and checking whether Friday works for a kickoff call.”",
    approvedTitle: "Proposal update approved by human",
    approvedBody: "Updated proposal for Kende Logistics approved before sending.",
    auditTrail: "AUD-2291 · proposal.approved · Alex K. (Owner) · Oct 24, 09:42 UTC",
    nextStep: "Kickoff call proposed for Friday",
  },
];

const PIPELINE_RECORDS: { personaId: PersonaId; name: string; stage: string; value: string }[] = [
  { personaId: "logistics", name: "Kende Logistics", stage: "Proposal sent", value: "$1,200" },
  {
    personaId: "agencies",
    name: "Monrovia Retail Co.",
    stage: "Follow-up due",
    value: "$1,800",
  },
  { personaId: "clinics", name: "Greenfield Clinic", stage: "New lead", value: "$950" },
];

const outcomeTracks = [
  {
    id: "pipeline",
    title: "Client Pipeline & Follow-ups",
    summary:
      "Keep every lead, conversation, and next step in one pipeline — then draft follow-ups that cite the record.",
    icon: Users,
    artifactLabel: "AI draft · waits for approval",
    artifact:
      "“Hi Maya — following up on proposal P-204 ($1,800). Does Thursday work for a 15-min call?”",
  },
  {
    id: "finance",
    title: "Finance & Approvals",
    summary:
      "Bills, invoices, budgets, and cash in one ledger — with maker-checker approval on sensitive spend.",
    icon: Wallet,
    artifactLabel: "Auto-approve under $1,000",
    artifact: "BILL-0142 · $2,400 → routed to a human approver",
    badges: [
      { label: "Beta", feature: "Full double-entry books" },
      { label: "Roadmap", feature: "Bank feeds" },
    ],
  },
  {
    id: "ai",
    title: "AI Teammates",
    summary:
      "Role-based agents prepare work, attach the evidence they used, and escalate sensitive decisions to a person.",
    icon: Bot,
    artifactLabel: "Evidence on every task",
    artifact: "Finance Agent · cited bill, ledger entry, and budget check",
  },
] as const;

const howItWorksSteps = [
  { title: "Connect your workspace", detail: "Start with your business details and services." },
  { title: "Add or import records", detail: "Bring contacts, documents, or CSV/PDF files." },
  { title: "Set approval limits", detail: "Choose what runs automatically and what waits." },
  { title: "Run the week", detail: "Review drafts, approve actions, and see the audit trail." },
] as const;

const guardrails = [
  { label: "Permission scopes", icon: KeyRound },
  { label: "Exportable records", icon: Download },
  { label: "CSV/PDF import", icon: FileSpreadsheet },
] as const;

const faqs = (trialDays: number) =>
  [
    {
      question: "Is there a free trial?",
      answer: `Yes. Every plan starts with a ${trialDays}-day trial with full access. The exact card requirement, price, and renewal date are confirmed on the plan and again before any charge.`,
    },
    {
      question: "Can I connect my own Meta/WhatsApp account?",
      answer:
        "Yes. Business and Agency include connecting your own Meta business Page, Instagram, and WhatsApp Business account through Meta sign-in. Posts and messages go live only after you connect real credentials and approve the action.",
    },
    {
      question: "What happens after the trial ends?",
      answer: `Your workspace and data stay safe. After ${trialDays} days you continue on a paid plan to keep using the assistant, AI employees, finance, and workflows. You can choose or change your plan from Billing before the trial ends.`,
    },
    {
      question: "Can I pay with mobile money?",
      answer:
        "The pricing section shows MTN Mobile Money and Orange Money as Live now or Coming soon depending on whether merchant numbers are active. Card availability is shown at checkout. All plan prices are in USD.",
    },
    {
      question: "Does Novixa pay my clients or send client invoices?",
      answer:
        "Not today. Novixa bills your Novixa subscription. Client invoicing and client payments are a separate workflow and are not implied by this pricing page.",
    },
    {
      question: "Will the AI send messages or move money without me?",
      answer:
        "No. Workflows include review and approval steps. Sensitive finance actions and outbound posts or messages require a human approver, and nothing is paid, published, or sent without the permissions you configure.",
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
  const [personaId, setPersonaId] = useState<PersonaId>("agencies");

  useEffect(() => {
    trackPublicEvent("page_view", { source: "homepage" });
  }, []);

  return (
    <div className="novixa-public bg-background text-foreground min-h-screen">
      <MarketingHeader />

      <main id="main-content">
        {/* Hero */}
        <section className="relative overflow-hidden">
          <div
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_70%_60%_at_15%_-10%,rgba(129,140,248,0.3),transparent_60%),radial-gradient(ellipse_55%_50%_at_85%_0%,rgba(196,181,253,0.3),transparent_55%)]"
            aria-hidden
          />
          <div
            className="pointer-events-none absolute inset-0 bg-[linear-gradient(to_right,rgba(15,23,42,0.05)_1px,transparent_1px),linear-gradient(to_bottom,rgba(15,23,42,0.05)_1px,transparent_1px)] bg-[size:56px_56px] [mask-image:radial-gradient(ellipse_65%_55%_at_50%_10%,black,transparent)]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-6xl px-5 pb-12 pt-14 sm:px-8 sm:pb-16 sm:pt-20">
            <div className="mx-auto max-w-3xl text-center">
              <span className="border-primary/70 bg-card/85 text-primary inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium shadow-sm backdrop-blur">
                <Sparkles className="h-3.5 w-3.5" aria-hidden />
                AI business operating system · {trial.days}-day trial
              </span>
              <h1 className="text-foreground mt-5 text-balance text-5xl font-semibold tracking-[-0.04em] sm:text-6xl md:text-7xl">
                Run your business with AI that does the work.
              </h1>
              <p className="text-muted-foreground mx-auto mt-5 max-w-2xl text-balance text-base leading-relaxed sm:text-lg">
                Novixa brings AI teammates, finance, approvals, workflows, and customer operations
                into one calm workspace. The AI drafts grounded work and asks a human before
                anything sensitive happens.
              </p>
              <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link
                  href={ROUTES.register}
                  className="focus-visible:ring-offset-background inline-flex h-12 items-center justify-center gap-2 rounded-full bg-indigo-600 px-6 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
                >
                  Start {trial.days}-day free trial
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </Link>
                <a
                  href="#demo"
                  className="border-border bg-card/85 text-foreground hover:bg-card inline-flex h-12 items-center justify-center gap-2 rounded-full border px-6 text-sm font-semibold backdrop-blur transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
                >
                  Try sample workflow
                </a>
              </div>
              <p className="text-muted-foreground mt-4 text-xs">
                {trial.days}-day free trial · Pay only when you continue · Prices in USD
              </p>

              {/* 1-line persona switcher */}
              <div className="mt-5 flex flex-wrap items-center justify-center gap-2">
                <span className="text-muted-foreground text-[11px] font-semibold uppercase tracking-[0.16em]">
                  Preview sample for
                </span>
                <div
                  role="group"
                  aria-label="Preview sample data for your business type"
                  className="border-border bg-card/85 inline-flex rounded-full border p-1 backdrop-blur"
                >
                  {PERSONAS.map((persona) => {
                    const active = persona.id === personaId;
                    return (
                      <button
                        key={persona.id}
                        type="button"
                        aria-pressed={active}
                        onClick={() => setPersonaId(persona.id)}
                        className={`focus-visible:ring-primary focus-visible:ring-offset-background rounded-full px-3 py-1 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
                          active
                            ? "bg-foreground text-background shadow-sm"
                            : "text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        {persona.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            <WorkspacePreview personaId={personaId} />
          </div>
        </section>

        {/* Modules: 3 outcome tracks */}
        <section
          id="product"
          className="border-border bg-muted/60 scroll-mt-24 border-y py-12 sm:py-16"
        >
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="grid gap-4 lg:grid-cols-[0.9fr_1.4fr] lg:items-end">
              <div>
                <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">
                  One workspace
                </p>
                <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                  Three outcome tracks. Less busywork.
                </h2>
              </div>
              <p className="text-muted-foreground max-w-2xl text-sm leading-relaxed sm:text-base">
                Start with the workflow that matters this week. Every track shares the same
                workspace, permissions, records, and audit trail.
              </p>
            </div>

            <div className="mt-7 grid gap-4 lg:grid-cols-3">
              {outcomeTracks.map((track) => {
                const Icon = track.icon;
                return (
                  <article
                    key={track.id}
                    className="border-border bg-card hover:border-primary flex flex-col rounded-3xl border p-5 transition hover:-translate-y-0.5 hover:shadow-[0_18px_50px_-30px_rgba(79,70,229,0.45)] motion-reduce:transition-none"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <span className="bg-accent text-primary flex h-10 w-10 items-center justify-center rounded-2xl">
                        <Icon className="h-5 w-5" aria-hidden />
                      </span>
                      {"badges" in track && track.badges ? (
                        <div className="flex flex-wrap justify-end gap-1.5">
                          {track.badges.map((badge) => (
                            <span
                              key={badge.label}
                              className="border-border bg-muted text-muted-foreground inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide"
                              title={badge.feature}
                            >
                              {badge.label}
                              <span className="normal-case tracking-normal opacity-80">
                                · {badge.feature}
                              </span>
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </div>
                    <h3 className="text-foreground mt-4 text-lg font-semibold tracking-tight">
                      {track.title}
                    </h3>
                    <p className="text-muted-foreground mt-1.5 text-sm leading-relaxed">
                      {track.summary}
                    </p>
                    <div className="border-border bg-muted/60 mt-4 rounded-2xl border p-3">
                      <p className="text-primary text-[10px] font-semibold uppercase tracking-[0.14em]">
                        {track.artifactLabel}
                      </p>
                      <p className="text-foreground mt-1 text-xs leading-relaxed">
                        {track.artifact}
                      </p>
                    </div>
                  </article>
                );
              })}
            </div>

            <div className="border-border bg-card text-foreground mt-4 flex flex-wrap gap-x-6 gap-y-2 rounded-2xl border px-4 py-3 text-xs">
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="text-primary h-3.5 w-3.5" aria-hidden />
                Workspace-scoped permissions
              </span>
              <span className="flex items-center gap-1.5">
                <Layers className="text-primary h-3.5 w-3.5" aria-hidden />
                Shared knowledge and context
              </span>
              <span className="flex items-center gap-1.5">
                <GitBranch className="text-primary h-3.5 w-3.5" aria-hidden />
                Automations you can pause
              </span>
            </div>
          </div>
        </section>

        {/* How it works + interactive demo */}
        <section id="how-it-works" className="scroll-mt-24 py-12 sm:py-16">
          <div className="mx-auto max-w-6xl px-5 sm:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">
                How it works
              </p>
              <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                From scattered work to a calmer week.
              </h2>
              <p className="text-muted-foreground mt-3 text-sm leading-relaxed sm:text-base">
                Four steps to set up. Then pick a sample workflow below and step through it yourself
                — nothing autoplays, and everything uses sample data.
              </p>
            </div>

            {/* Compact horizontal stepper directly above the demo */}
            <ol className="mx-auto mt-6 grid max-w-5xl gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {howItWorksSteps.map((step, index) => (
                <li
                  key={step.title}
                  className="border-border bg-card flex items-start gap-2.5 rounded-2xl border px-3 py-2.5"
                >
                  <span className="bg-foreground text-background flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-bold">
                    {index + 1}
                  </span>
                  <span>
                    <span className="text-foreground block text-xs font-semibold">
                      {step.title}
                    </span>
                    <span className="text-muted-foreground mt-0.5 block text-[11px] leading-snug">
                      {step.detail}
                    </span>
                  </span>
                </li>
              ))}
            </ol>

            <div id="demo" className="mt-4 scroll-mt-24">
              <InteractiveDemo />
            </div>
          </div>
        </section>

        <PricingSection />

        {/* Assisted setup */}
        <section
          id="setup"
          className="border-border bg-muted/70 scroll-mt-24 border-y py-12 sm:py-16"
        >
          <div className="mx-auto grid max-w-6xl gap-8 px-5 sm:px-8 lg:grid-cols-[0.9fr_1.1fr] lg:items-start">
            <div className="lg:sticky lg:top-24">
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">
                Assisted setup
              </p>
              <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                Bring your team. We will help with the rest.
              </h2>
              <p className="text-muted-foreground mt-3 text-sm leading-relaxed sm:text-base">
                Tell us what you want to set up — importing contacts, organising knowledge,
                configuring follow-ups, or training the team. We reply with a simple plan and no
                pressure to subscribe.
              </p>
              <ul className="text-foreground mt-5 space-y-2.5 text-sm">
                {[
                  "A real person reviews your request",
                  "No account needed to ask",
                  "We confirm scope, timing, and any cost before work starts",
                  "Your details are used only to reply to this request",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="text-primary mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <Suspense
              fallback={
                <div className="border-border bg-card h-[30rem] animate-pulse rounded-[1.75rem] border" />
              }
            >
              <SetupRequestForm />
            </Suspense>
          </div>
        </section>

        {/* Why Novixa + FAQ */}
        <section id="about" className="scroll-mt-24 py-12 sm:py-16">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 sm:px-8 lg:grid-cols-2">
            <div>
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.2em]">
                Why Novixa
              </p>
              <h2 className="text-foreground mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                Practical AI for operators, not spectators.
              </h2>
              <p className="text-muted-foreground mt-3 text-sm leading-relaxed sm:text-base">
                Novixa is built for founders and small teams who need software to carry real work:
                follow-ups, customer replies, internal knowledge, and repeatable operations. It is
                designed in Liberia for teams that need clear pricing and payment paths that fit
                their market.
              </p>

              <div className="mt-5 space-y-2.5">
                {PRODUCT_PILLARS.map((pillar) => {
                  const Icon = pillar.icon;
                  return (
                    <div
                      key={pillar.id}
                      className="border-border bg-card flex items-start gap-3 rounded-2xl border p-3.5"
                    >
                      <span className="bg-accent text-primary flex h-9 w-9 shrink-0 items-center justify-center rounded-xl">
                        <Icon className="h-4 w-4" aria-hidden />
                      </span>
                      <div>
                        <h3 className="text-foreground text-sm font-semibold">{pillar.title}</h3>
                        <p className="text-muted-foreground mt-0.5 text-xs leading-relaxed">
                          {pillar.summary}
                        </p>
                      </div>
                    </div>
                  );
                })}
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

              <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2">
                <Link
                  href={ROUTES.about}
                  className="text-primary hover:text-primary focus-visible:ring-primary inline-flex items-center gap-1.5 rounded-full text-sm font-semibold underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                >
                  Read the full story
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </Link>
                <Link
                  href="/security-and-data"
                  className="text-muted-foreground hover:text-foreground focus-visible:ring-primary inline-flex items-center gap-1.5 rounded-full text-sm font-medium underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
                >
                  <ShieldCheck className="h-4 w-4" aria-hidden />
                  Security &amp; Data note
                </Link>
              </div>

              <div className="text-muted-foreground mt-5 flex flex-wrap gap-2 text-xs">
                {["Built in Liberia", "USD pricing", "Human support", "Cancel anytime"].map(
                  (label) => (
                    <span
                      key={label}
                      className="border-border bg-card rounded-full border px-3 py-1.5"
                    >
                      {label}
                    </span>
                  ),
                )}
              </div>
            </div>

            <div id="faq" className="scroll-mt-24">
              <h2 className="text-foreground text-2xl font-semibold tracking-tight">
                Questions, answered
              </h2>
              <div className="divide-border border-border bg-card mt-4 divide-y rounded-3xl border">
                {faqs(trial.days).map((faq) => (
                  <details key={faq.question} className="group p-4 sm:p-5">
                    <summary className="text-foreground focus-visible:ring-primary flex cursor-pointer list-none items-center justify-between gap-4 rounded-lg text-sm font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2">
                      {faq.question}
                      <span className="text-primary transition group-open:rotate-45" aria-hidden>
                        +
                      </span>
                    </summary>
                    <p className="text-muted-foreground mt-2.5 text-sm leading-relaxed">
                      {faq.answer}
                    </p>
                  </details>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="px-5 pb-16 sm:px-8">
          <div className="mx-auto max-w-6xl overflow-hidden rounded-[2rem] bg-slate-950 px-6 py-12 text-center text-white sm:px-12">
            <div
              className="bg-primary/30 pointer-events-none mx-auto mb-7 h-20 w-20 rounded-full blur-2xl"
              aria-hidden
            />
            <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
              Start with {trial.days} days free. Keep what works.
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-balance text-sm leading-relaxed text-slate-300 sm:text-base">
              Create a workspace, run the modules with your own data, and choose a paid plan when
              the trial ends. No long contract, and your records stay yours.
            </p>
            <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link
                href={ROUTES.register}
                className="inline-flex h-12 items-center justify-center gap-2 rounded-full bg-white px-6 text-sm font-semibold text-slate-950 transition hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-slate-950"
              >
                Start {trial.days}-day free trial
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
              <Link
                href="/#setup"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-full border border-white/30 px-6 text-sm font-semibold text-white transition hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-slate-950"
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

function WorkspacePreview({ personaId }: { personaId: PersonaId }) {
  const persona = PERSONAS.find((item) => item.id === personaId) ?? PERSONAS[0];
  const [proofMode, setProofMode] = useState<"drafted" | "approved">("drafted");
  const approved = proofMode === "approved";

  return (
    <div className="relative mx-auto mt-10 max-w-5xl">
      <div
        className="absolute -inset-4 rounded-[2.5rem] bg-gradient-to-br from-indigo-200/50 via-violet-100/40 to-transparent blur-2xl"
        aria-hidden
      />
      <div className="border-border bg-card/95 relative overflow-hidden rounded-[1.75rem] border shadow-[0_40px_120px_-50px_rgba(30,41,59,0.55)] backdrop-blur">
        <div className="border-border bg-muted/80 flex items-center justify-between gap-3 border-b px-4 py-3">
          <div className="flex items-center gap-1.5" aria-hidden>
            <span className="h-2.5 w-2.5 rounded-full bg-rose-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-amber-300" />
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-300" />
          </div>
          <span className="border-foreground/30 bg-background text-foreground rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide">
            Sample data · workspace preview
          </span>
          <span className="text-muted-foreground hidden text-[11px] sm:inline">app.novixa.ai</span>
        </div>

        <div className="grid lg:grid-cols-[190px_1fr]">
          <aside className="border-border bg-muted/50 hidden border-r p-4 lg:block">
            <p className="text-muted-foreground text-[10px] font-semibold uppercase tracking-[0.18em]">
              Workspace
            </p>
            <div className="mt-3 space-y-1">
              {[
                { label: "Command Center", icon: Layers, active: true },
                { label: "AI Employees", icon: Bot },
                { label: "Finance", icon: Wallet },
                { label: "Approvals", icon: ShieldCheck },
                { label: "CRM", icon: Users },
                { label: "Workflows", icon: GitBranch },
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
            <div className="border-border bg-accent mt-8 rounded-2xl border p-3">
              <Bot className="text-primary h-4 w-4" aria-hidden />
              <p className="text-foreground mt-2 text-[11px] font-medium leading-relaxed">
                Assistant has 3 suggested follow-ups.
              </p>
            </div>
          </aside>

          <div className="p-4 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-foreground text-sm font-semibold">Good morning, Alex</p>
                <p className="text-muted-foreground text-xs">
                  Here is what needs attention this week.
                </p>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 dark:bg-emerald-400/15 dark:text-emerald-200">
                <BadgeCheck className="h-3.5 w-3.5" aria-hidden />
                Trial · 30 days
              </span>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {[
                { label: "Active leads", value: "24", note: "+6 this week" },
                { label: "Open conversations", value: "8", note: "2 waiting on you" },
                { label: "Workflows running", value: "5", note: "All healthy" },
              ].map((metric) => (
                <div key={metric.label} className="border-border bg-card rounded-2xl border p-3.5">
                  <p className="text-muted-foreground text-[11px] font-medium">{metric.label}</p>
                  <p className="text-foreground mt-1 text-2xl font-semibold tracking-tight">
                    {metric.value}
                  </p>
                  <p className="text-muted-foreground text-[11px]">{metric.note}</p>
                </div>
              ))}
            </div>

            <div className="mt-4 grid gap-3 md:grid-cols-[1.05fr_0.95fr]">
              <div className="border-border bg-card rounded-2xl border p-4">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-foreground text-xs font-semibold">Pipeline</p>
                  <span className="border-foreground/25 bg-background text-foreground rounded-full border px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide">
                    Sample data
                  </span>
                </div>
                <div className="mt-3 space-y-2">
                  {PIPELINE_RECORDS.map((row) => {
                    const active = row.personaId === personaId;
                    return (
                      <div
                        key={row.name}
                        aria-current={active ? "true" : undefined}
                        className={`flex items-center gap-3 rounded-xl border px-2.5 py-2 transition ${
                          active ? "border-primary bg-accent/70" : "border-transparent"
                        }`}
                      >
                        <span
                          className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold ${
                            active
                              ? "bg-primary text-primary-foreground"
                              : "bg-muted text-muted-foreground"
                          }`}
                        >
                          {row.name.slice(0, 2).toUpperCase()}
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="text-foreground flex items-center gap-2 truncate text-xs font-medium">
                            {row.name}
                            {active ? (
                              <span className="bg-primary text-primary-foreground shrink-0 rounded-full px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide">
                                Viewing
                              </span>
                            ) : null}
                          </p>
                          <p className="text-muted-foreground truncate text-[11px]">
                            {active ? persona.stage : row.stage}
                          </p>
                        </div>
                        <span className="text-foreground text-xs font-semibold">{row.value}</span>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Living Proof card */}
              <div className="border-border bg-accent rounded-2xl border p-4">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-foreground flex items-center gap-1.5 text-xs font-semibold">
                    <Sparkles className="text-primary h-4 w-4" aria-hidden />
                    Living Proof
                  </p>
                  <span className="border-foreground/25 bg-background text-foreground rounded-full border px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide">
                    Sample record
                  </span>
                </div>

                <div
                  role="group"
                  aria-label="Living proof state"
                  className="border-border bg-card mt-3 grid grid-cols-2 gap-1 rounded-full border p-1"
                >
                  {(
                    [
                      { id: "drafted", label: "Drafted by AI" },
                      { id: "approved", label: "Approved by Human" },
                    ] as const
                  ).map((option) => {
                    const active = proofMode === option.id;
                    return (
                      <button
                        key={option.id}
                        type="button"
                        aria-pressed={active}
                        onClick={() => setProofMode(option.id)}
                        className={`focus-visible:ring-primary focus-visible:ring-offset-background rounded-full px-2 py-1.5 text-[11px] font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 ${
                          active
                            ? "bg-foreground text-background shadow-sm"
                            : "text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        {option.label}
                      </button>
                    );
                  })}
                </div>

                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
                      approved
                        ? "bg-emerald-100 text-emerald-900 dark:bg-emerald-400/20 dark:text-emerald-100"
                        : "border-foreground/25 bg-background text-foreground border"
                    }`}
                  >
                    {approved ? (
                      <BadgeCheck className="h-3 w-3" aria-hidden />
                    ) : (
                      <Sparkles className="h-3 w-3" aria-hidden />
                    )}
                    {approved ? "Human approved" : "AI draft · awaiting human"}
                  </span>
                  <span className="text-muted-foreground text-[11px] font-medium">
                    {persona.recordName}
                  </span>
                </div>

                <p className="text-foreground mt-2.5 text-xs font-semibold">
                  {approved ? persona.approvedTitle : persona.draftedTitle}
                </p>
                <p className="text-foreground mt-1 text-xs leading-relaxed">
                  {approved ? persona.approvedBody : persona.draftedBody}
                </p>

                <div className="border-border bg-card mt-3 space-y-1.5 rounded-xl border p-2.5">
                  <p className="text-muted-foreground text-[10px] font-semibold uppercase tracking-[0.12em]">
                    Record citation
                  </p>
                  <p className="text-foreground break-words text-[11px] leading-snug">
                    {persona.citation}
                  </p>
                  {approved ? (
                    <>
                      <p className="text-muted-foreground pt-1 text-[10px] font-semibold uppercase tracking-[0.12em]">
                        Audit trail
                      </p>
                      <p className="text-foreground break-words text-[11px] leading-snug">
                        {persona.auditTrail}
                      </p>
                      <p className="text-muted-foreground text-[11px] leading-snug">
                        {persona.nextStep}
                      </p>
                    </>
                  ) : (
                    <p className="text-muted-foreground text-[11px] leading-snug">
                      Prepared from workspace records. Nothing is sent until a human approves.
                    </p>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <p className="text-muted-foreground mt-3 text-center text-[11px]">
        Illustrative interface with sample data. Your workspace starts empty until you add records.
      </p>
    </div>
  );
}
