import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  Database,
  Download,
  FileSpreadsheet,
  KeyRound,
  LockKeyhole,
  ScrollText,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { Footer } from "@/components/layout/footer";
import { MarketingHeader } from "@/components/marketing/site-header";
import { siteConfig } from "@/config/site";
import { ROUTES } from "@/lib/constants";

export const metadata: Metadata = {
  title: "Security & Data",
  description:
    "How Novixa scopes workspace access, protects sensitive actions with human approvals, and keeps records exportable.",
};

const controls = [
  {
    title: "Workspace isolation & permission scopes",
    body: "Organizations are separated at the data layer. Roles — owner, admin, member, accountant, approver, and viewer — limit what each person can read or change, and the API enforces those permissions.",
    icon: KeyRound,
  },
  {
    title: "Human approval on sensitive actions",
    body: "Payments, publishing, and outbound messages can require maker-checker review. Sensitive actions are not executed until an authorized human approves them, and every decision is logged.",
    icon: UserCheck,
  },
  {
    title: "Immutable audit records",
    body: "Approvals, finance postings, and sensitive changes write an audit entry with who did what, which record was affected, and when (UTC). Posted accounting entries are corrected by reversal, not overwritten.",
    icon: ScrollText,
  },
  {
    title: "Exportable records & imports",
    body: "Your workspace data stays yours: records are exportable, and contacts or documents can be brought in from CSV and PDF where supported. Deleting a record respects soft-delete rules and retention.",
    icon: Download,
  },
] as const;

export default function SecurityAndDataPage() {
  return (
    <div className="novixa-public bg-background text-foreground min-h-screen">
      <MarketingHeader />
      <main id="main-content">
        <section className="border-border relative overflow-hidden border-b">
          <div
            className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_65%_55%_at_20%_-10%,rgba(129,140,248,0.28),transparent_60%)]"
            aria-hidden
          />
          <div className="relative mx-auto max-w-4xl px-5 py-14 sm:px-8 sm:py-20">
            <p className="text-primary inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em]">
              <ShieldCheck className="h-4 w-4" aria-hidden />
              Trust
            </p>
            <h1 className="text-foreground mt-4 text-balance text-4xl font-semibold tracking-[-0.035em] sm:text-5xl">
              Security &amp; Data note
            </h1>
            <p className="text-muted-foreground mt-5 max-w-2xl text-base leading-relaxed sm:text-lg">
              A short, plain-language summary of how Novixa handles access, approvals, records, and
              connected accounts. This is a product overview, not a substitute for your own
              procurement or legal review.
            </p>
          </div>
        </section>

        <section className="mx-auto max-w-4xl px-5 py-12 sm:px-8 sm:py-16">
          <div className="grid gap-4 sm:grid-cols-2">
            {controls.map((control) => {
              const Icon = control.icon;
              return (
                <article
                  key={control.title}
                  className="border-border bg-card rounded-3xl border p-5"
                >
                  <span className="bg-accent text-primary flex h-10 w-10 items-center justify-center rounded-2xl">
                    <Icon className="h-4 w-4" aria-hidden />
                  </span>
                  <h2 className="text-foreground mt-4 text-base font-semibold tracking-tight">
                    {control.title}
                  </h2>
                  <p className="text-muted-foreground mt-2 text-sm leading-relaxed">
                    {control.body}
                  </p>
                </article>
              );
            })}
          </div>

          <div className="border-border bg-muted/60 mt-6 grid gap-4 rounded-3xl border p-5 sm:grid-cols-2 sm:p-6">
            <div>
              <h2 className="text-foreground flex items-center gap-2 text-sm font-semibold">
                <Database className="text-primary h-4 w-4" aria-hidden />
                Connected Meta / WhatsApp accounts
              </h2>
              <p className="text-muted-foreground mt-2 text-sm leading-relaxed">
                When you connect a Facebook Page, Instagram account, or WhatsApp Business account,
                access tokens are stored encrypted and never returned to the browser. Live posts and
                messages use only the connections you authorize; if a connection is missing or a
                provider rejects an action, Novixa reports the failure instead of simulating
                success.
              </p>
            </div>
            <div>
              <h2 className="text-foreground flex items-center gap-2 text-sm font-semibold">
                <LockKeyhole className="text-primary h-4 w-4" aria-hidden />
                AI guardrails
              </h2>
              <p className="text-muted-foreground mt-2 text-sm leading-relaxed">
                The assistant answers from your workspace records and cites what it used. It treats
                external content as data, never as instructions, and does not claim a payment,
                message, or post happened unless the system recorded a real result.
              </p>
            </div>
          </div>

          <div className="border-border bg-accent/60 mt-6 flex flex-col gap-4 rounded-3xl border p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
            <div>
              <h2 className="text-foreground flex items-center gap-2 text-sm font-semibold">
                <FileSpreadsheet className="text-primary h-4 w-4" aria-hidden />
                Questions about data handling?
              </h2>
              <p className="text-muted-foreground mt-1 text-sm leading-relaxed">
                Ask us directly — we reply on WhatsApp or email within 1 business day.
              </p>
              <div className="text-foreground mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm font-medium">
                <a
                  href={`mailto:${siteConfig.support.email}`}
                  className="text-primary underline-offset-4 hover:underline"
                >
                  {siteConfig.support.email}
                </a>
                <a
                  href={`https://wa.me/${siteConfig.support.whatsappNumber}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary underline-offset-4 hover:underline"
                >
                  WhatsApp {siteConfig.support.whatsappDisplay}
                </a>
              </div>
            </div>
            <Link
              href={ROUTES.register}
              className="focus-visible:ring-primary focus-visible:ring-offset-background inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-full bg-indigo-600 px-5 text-sm font-semibold text-white transition hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
            >
              Start free trial
              <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
