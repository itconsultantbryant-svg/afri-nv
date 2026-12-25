"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Bot,
  CheckCircle2,
  LayoutDashboard,
  Lightbulb,
  MessageCircle,
  RotateCcw,
  ShieldCheck,
  Target,
  Users,
  Wallet,
  Workflow,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { ROUTES } from "@/lib/constants";
import { trackPublicEvent } from "@/lib/public-analytics";
import { cn } from "@/lib/utils/cn";

type DemoMetric = { label: string; value: string; note: string };
type DemoRecord = { title: string; detail: string; status: string };
type DemoStep = {
  id: string;
  label: string;
  title: string;
  prompt: string;
  answer: string;
  metrics: DemoMetric[];
  records: DemoRecord[];
  recommendation?: string;
};
type DemoScenario = {
  id: string;
  label: string;
  icon: LucideIcon;
  workspace: string;
  detail: string;
  steps: DemoStep[];
};

const WORKSPACE_ITEMS = [
  { label: "Command Center", icon: LayoutDashboard },
  { label: "AI Employees", icon: Bot },
  { label: "Finance", icon: Wallet },
  { label: "Approvals", icon: ShieldCheck },
  { label: "CRM clients", icon: Users },
  { label: "Workflows", icon: Workflow },
  { label: "Goals", icon: Target },
  { label: "Knowledge", icon: BookOpen },
] as const;

const SCENARIOS: DemoScenario[] = [
  {
    id: "vendor-bill",
    label: "Approve $2,400 vendor bill",
    icon: ShieldCheck,
    workspace: "Approvals",
    detail:
      "Novixa drafts the payment request with evidence attached, then waits for a named human approver because the bill is above the $1,000 auto-approval limit. Payment release stays a separate finance step.",
    steps: [
      {
        id: "drafted",
        label: "Drafted by AI",
        title: "AI prepares the vendor bill for human review",
        prompt: "Pay the $2,400 vendor bill from petty cash.",
        answer:
          "I drafted the payment request but cannot release it. This bill is above the $1,000 auto-approval limit, so maker-checker requires a second approver. The bill, ledger entry, and budget check are attached.",
        metrics: [
          { label: "Bill amount", value: "$2,400", note: "BILL-0142 · Monrovia Printers" },
          { label: "Auto-approve limit", value: "$1,000", note: "maker-checker applies" },
          { label: "Status", value: "Awaiting human", note: "approval required" },
          { label: "Evidence", value: "3 records", note: "bill · ledger · budget" },
        ],
        records: [
          {
            title: "Vendor bill · BILL-0142",
            detail: "Monrovia Printers · $2,400 · due Oct 28 · attached to request",
            status: "Cited",
          },
          {
            title: "Ledger reference · EXP-2231",
            detail: "Accounts payable · Operations department · sample ledger entry",
            status: "Cited",
          },
          {
            title: "Budget check · Operations",
            detail: "$3,200 remaining after this bill · within monthly budget",
            status: "Passed",
          },
        ],
        recommendation:
          "An owner or admin must approve. The person who drafted the request cannot approve it alone.",
      },
      {
        id: "review",
        label: "Human reviews",
        title: "A named human checks the evidence",
        prompt: "Open BILL-0142 and verify the vendor, budget, and duplicate check.",
        answer:
          "Monrovia Printers matches the vendor record, the amount fits the Operations budget, and no duplicate bill exists. Approving changes the bill to approved — it does not send money.",
        metrics: [
          { label: "Vendor", value: "Verified", note: "matches vendor record" },
          { label: "Duplicate check", value: "Clear", note: "no matching bill" },
          { label: "Budget", value: "OK", note: "$3,200 remaining" },
          { label: "Approver", value: "Owner / Admin", note: "role enforced" },
        ],
        records: [
          {
            title: "Approval request · APR-0091",
            detail: "Created by Finance AI · awaits a second approver",
            status: "Pending",
          },
          {
            title: "Rule applied · amount > $1,000",
            detail: "Maker-checker is enforced in the API, not only the interface",
            status: "Enforced",
          },
          {
            title: "Audit trail",
            detail: "Append-only log prepared · no decision recorded yet",
            status: "Open",
          },
        ],
        recommendation: "Approve the bill, then handle payment release separately in Finance.",
      },
      {
        id: "approved",
        label: "Human approves",
        title: "Approved by a human and written to the audit log",
        prompt: "Approve BILL-0142 as owner.",
        answer:
          "Approved by Alex K. (Owner) at 09:42 UTC. The approval is recorded in the audit log and the bill is ready for payment release. No money moves in this demo, and release is never automatic from chat.",
        metrics: [
          { label: "Status", value: "Approved", note: "ready for payment release" },
          { label: "Decided by", value: "Alex K.", note: "Owner · sample approver" },
          { label: "Audit ID", value: "AUD-2291", note: "immutable entry" },
          { label: "Payment", value: "Not released", note: "separate finance step" },
        ],
        records: [
          {
            title: "Approval · BILL-0142",
            detail: "Approved by Alex K. (Owner) · Oct 24, 09:42 UTC",
            status: "Approved",
          },
          {
            title: "Audit log · AUD-2291",
            detail: "approval.recorded · actor, role, record ID, and timestamp",
            status: "Logged",
          },
          {
            title: "Payment step",
            detail: "Still pending in Finance · this demo moves no money",
            status: "Separate step",
          },
        ],
        recommendation:
          "Release payment from Finance when ready. Every action keeps its own audit entry.",
      },
    ],
  },
  {
    id: "overdue-proposal",
    label: "Chase overdue proposal",
    icon: MessageCircle,
    workspace: "CRM clients",
    detail:
      "Novixa finds the overdue proposal from CRM activity, drafts a short WhatsApp or email follow-up that cites the record, and waits for a human to approve the send.",
    steps: [
      {
        id: "spot",
        label: "Spot overdue",
        title: "Find the overdue proposal worth chasing today",
        prompt: "Which proposal is overdue and worth chasing today?",
        answer:
          "Monrovia Retail Co. viewed proposal P-204 twice, asked about onboarding two days ago, and has not replied since. It is 4 days overdue for follow-up.",
        metrics: [
          { label: "Deal value", value: "$1,800", note: "proposal P-204" },
          { label: "Proposal views", value: "2", note: "last viewed 2 days ago" },
          { label: "Overdue", value: "4 days", note: "since last reply" },
          { label: "Next action", value: "Follow up", note: "WhatsApp or email" },
        ],
        records: [
          {
            title: "Proposal P-204 · $1,800",
            detail: "Sent 9 days ago · viewed twice · onboarding question logged",
            status: "Overdue",
          },
          {
            title: "Contact · Maya Johnson",
            detail: "Operations Manager at Monrovia Retail Co. · budget holder",
            status: "Cited",
          },
          {
            title: "CRM activity",
            detail: "Last client reply 4 days ago · follow-up task unassigned",
            status: "Source",
          },
        ],
        recommendation:
          "Send one short follow-up on WhatsApp or email before offering a quick call.",
      },
      {
        id: "draft",
        label: "AI drafts follow-up",
        title: "AI drafts a short follow-up from real records",
        prompt: "Draft a helpful WhatsApp follow-up for Maya.",
        answer:
          "Draft ready: “Hi Maya — following up on proposal P-204 ($1,800). Happy to walk through the onboarding timeline — does Thursday work for a 15-minute call?” It cites the proposal and CRM activity, and waits for your approval before sending.",
        metrics: [
          { label: "Channel", value: "WhatsApp / Email", note: "your choice" },
          { label: "Length", value: "Short", note: "3 sentences" },
          { label: "Tone", value: "Helpful", note: "no pressure" },
          { label: "Status", value: "Draft", note: "not sent" },
        ],
        records: [
          {
            title: "Draft cites · P-204 + CRM activity",
            detail: "Proposal value, last view, and Maya's onboarding question",
            status: "Grounded",
          },
          {
            title: "Recipient · Maya Johnson",
            detail: "Monrovia Retail Co. · WhatsApp or work email on file",
            status: "Ready",
          },
          {
            title: "Approval gate",
            detail: "Outbound message requires a human approval before send",
            status: "Required",
          },
        ],
        recommendation: "Review the wording, then approve the send yourself.",
      },
      {
        id: "sent",
        label: "Human sends",
        title: "Human approves the send and the follow-up is logged",
        prompt: "Approve sending the follow-up to Maya.",
        answer:
          "Sent after human approval from the connected channel. A follow-up task is scheduled for 3 days and the CRM timeline records what was sent, when, and by whom. In this demo no real message leaves your browser.",
        metrics: [
          { label: "Status", value: "Sent", note: "sample result" },
          { label: "Channel", value: "WhatsApp", note: "approved template" },
          { label: "Audit ID", value: "AUD-2314", note: "message.approved" },
          { label: "Follow-up", value: "In 3 days", note: "task scheduled" },
        ],
        records: [
          {
            title: "Message activity",
            detail: "Logged to CRM timeline · Oct 24, 10:05 UTC · by Alex K.",
            status: "Logged",
          },
          {
            title: "Audit log · AUD-2314",
            detail: "message.approved · record ID, channel, and approver",
            status: "Logged",
          },
          {
            title: "Follow-up task",
            detail: "Due in 3 days if Maya has not replied · assigned to owner",
            status: "Scheduled",
          },
        ],
        recommendation:
          "Wait for the reply. If there is none, the scheduled task brings it back to you.",
      },
    ],
  },
];

export function InteractiveDemo() {
  const [scenarioIndex, setScenarioIndex] = useState(0);
  const [stepIndex, setStepIndex] = useState(0);
  const scenario = SCENARIOS[scenarioIndex];
  const step = scenario.steps[stepIndex];
  const completed = stepIndex === scenario.steps.length - 1;
  const progress = useMemo(
    () => ((stepIndex + 1) / scenario.steps.length) * 100,
    [stepIndex, scenario.steps.length],
  );

  function selectScenario(nextIndex: number) {
    setScenarioIndex(nextIndex);
    setStepIndex(0);
    trackPublicEvent("demo_started", {
      source: "homepage",
      planCode: SCENARIOS[nextIndex].id,
    });
  }

  function goToStep(nextStep: number) {
    setStepIndex(nextStep);
    trackPublicEvent("demo_step_completed", {
      source: "homepage",
      step: `${scenario.id}:${nextStep + 1}`,
    });
  }

  function next() {
    if (stepIndex >= scenario.steps.length - 1) return;
    const nextStep = stepIndex + 1;
    goToStep(nextStep);
    if (nextStep === scenario.steps.length - 1) {
      trackPublicEvent("demo_completed", { source: "homepage", planCode: scenario.id });
    }
  }

  function back() {
    setStepIndex((value) => Math.max(0, value - 1));
  }

  function reset() {
    setStepIndex(0);
  }

  return (
    <div className="border-border bg-card overflow-hidden rounded-[2rem] border shadow-[0_24px_80px_-40px_rgba(30,41,59,0.4)]">
      <div className="border-border bg-muted/80 flex flex-col gap-3 border-b px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div
          className="flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Choose a sample workflow"
        >
          {SCENARIOS.map((item, index) => {
            const Icon = item.icon;
            const active = index === scenarioIndex;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => selectScenario(index)}
                aria-pressed={active}
                className={cn(
                  "focus-visible:ring-offset-background focus-visible:ring-primary inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
                  active
                    ? "bg-primary text-primary-foreground shadow-sm"
                    : "border-border bg-card text-foreground hover:bg-muted border",
                )}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden />
                {item.label}
              </button>
            );
          })}
        </div>
        <span className="border-foreground/25 bg-background text-foreground inline-flex w-fit items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide">
          Sample data
        </span>
      </div>

      {/* User-driven step controls — no autoplay */}
      <div className="border-border bg-card flex flex-wrap items-center gap-2 border-b px-4 py-3 sm:px-6">
        <ol className="flex flex-wrap items-center gap-1.5" aria-label="Scenario steps">
          {scenario.steps.map((item, index) => {
            const active = index === stepIndex;
            const done = index < stepIndex;
            return (
              <li key={item.id} className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => goToStep(index)}
                  aria-current={active ? "step" : undefined}
                  className={cn(
                    "focus-visible:ring-primary focus-visible:ring-offset-background inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
                    active
                      ? "bg-foreground text-background"
                      : done
                        ? "bg-accent text-primary"
                        : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  )}
                >
                  <span className="text-[10px] font-bold">{index + 1}</span>
                  {item.label}
                </button>
                {index < scenario.steps.length - 1 ? (
                  <span className="bg-border hidden h-px w-4 sm:block" aria-hidden />
                ) : null}
              </li>
            );
          })}
        </ol>
        <span className="text-muted-foreground ml-auto text-xs" aria-live="polite">
          Step {stepIndex + 1} of {scenario.steps.length}
        </span>
      </div>

      <div className="grid gap-0 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="border-border border-b p-5 sm:p-7 lg:border-b-0 lg:border-r">
          <div className="flex items-start gap-3">
            <span className="bg-accent text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl">
              <scenario.icon className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.16em]">
                {scenario.workspace} · {step.label}
              </p>
              <h3 className="text-foreground mt-1 text-lg font-semibold tracking-tight">
                {step.title}
              </h3>
              <p className="sr-only" aria-live="polite">
                {scenario.label}, step {stepIndex + 1} of {scenario.steps.length}: {step.title}
              </p>
            </div>
          </div>

          <div className="mt-5 space-y-3">
            <div className="dark:bg-primary dark:text-primary-foreground ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-slate-900 px-4 py-3 text-sm text-white">
              {step.prompt}
            </div>
            <div className="border-border bg-accent text-foreground max-w-[94%] rounded-2xl rounded-bl-md border px-4 py-3 text-sm leading-relaxed">
              {step.answer}
            </div>
          </div>

          <div
            className="mt-5 grid grid-cols-2 gap-3 xl:grid-cols-4"
            aria-label={`${step.label} sample metrics`}
          >
            {step.metrics.map((metric) => (
              <div key={metric.label} className="border-border bg-card rounded-2xl border p-3.5">
                <p className="text-muted-foreground text-[11px] font-medium">{metric.label}</p>
                <p className="text-foreground mt-1 text-lg font-semibold tracking-tight">
                  {metric.value}
                </p>
                <p className="text-muted-foreground mt-1 text-[11px] leading-snug">{metric.note}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-2" aria-label={`${step.label} sample records`}>
            {step.records.map((record) => (
              <div
                key={record.title}
                className="border-border bg-card flex items-start justify-between gap-3 rounded-2xl border px-4 py-3"
              >
                <div className="min-w-0">
                  <p className="text-foreground text-sm font-semibold">{record.title}</p>
                  <p className="text-muted-foreground mt-0.5 text-xs leading-relaxed">
                    {record.detail}
                  </p>
                </div>
                <span className="bg-accent text-primary shrink-0 rounded-full px-2 py-1 text-[10px] font-semibold">
                  {record.status}
                </span>
              </div>
            ))}
          </div>

          {step.recommendation ? (
            <div className="border-border bg-accent mt-4 flex items-start gap-3 rounded-2xl border p-4">
              <Lightbulb className="text-primary mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <p className="text-foreground text-xs leading-relaxed">
                <span className="font-semibold">Recommended next step:</span> {step.recommendation}
              </p>
            </div>
          ) : null}

          <div className="mt-6 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={back}
              disabled={stepIndex === 0}
              className="border-border bg-card text-foreground hover:bg-muted focus-visible:ring-primary focus-visible:ring-offset-background inline-flex h-10 items-center gap-1.5 rounded-full border px-4 text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden />
              Back
            </button>
            {completed ? (
              <button
                type="button"
                onClick={reset}
                className="bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:ring-primary focus-visible:ring-offset-background inline-flex h-10 items-center gap-1.5 rounded-full px-4 text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                <RotateCcw className="h-4 w-4" aria-hidden />
                Restart scenario
              </button>
            ) : (
              <button
                type="button"
                onClick={next}
                className="bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:ring-primary focus-visible:ring-offset-background inline-flex h-10 items-center gap-1.5 rounded-full px-4 text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                Next step
                <ArrowRight className="h-4 w-4" aria-hidden />
              </button>
            )}
            {completed ? (
              <Link
                href={ROUTES.register}
                className="focus-visible:ring-primary focus-visible:ring-offset-background dark:bg-card dark:text-foreground dark:hover:bg-muted inline-flex h-10 items-center gap-1.5 rounded-full bg-slate-900 px-4 text-sm font-semibold text-white transition hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
              >
                Start 30-day trial
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
            ) : null}
          </div>
          <div
            className="bg-muted mt-3 h-1.5 overflow-hidden rounded-full"
            role="progressbar"
            aria-label="Scenario progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(progress)}
          >
            <div
              className="bg-primary h-full rounded-full transition-all duration-300 motion-reduce:transition-none"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        <aside className="bg-muted/60 p-5 sm:p-7">
          <p className="text-muted-foreground text-xs font-semibold uppercase tracking-[0.16em]">
            Inside your workspace
          </p>
          <nav className="mt-3 space-y-1" aria-label="Demo workspace preview">
            {WORKSPACE_ITEMS.map((item) => {
              const ItemIcon = item.icon;
              const active = item.label === scenario.workspace;
              return (
                <div
                  key={item.label}
                  className={cn(
                    "flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm",
                    active
                      ? "bg-card text-foreground font-semibold shadow-sm"
                      : "text-muted-foreground",
                  )}
                  aria-current={active ? "step" : undefined}
                >
                  <ItemIcon className={cn("h-4 w-4", active && "text-primary")} aria-hidden />
                  {item.label}
                  {active ? (
                    <span className="bg-accent text-primary ml-auto rounded-full px-2 py-0.5 text-[10px] font-semibold">
                      Viewing
                    </span>
                  ) : null}
                </div>
              );
            })}
          </nav>

          <p className="text-muted-foreground mt-6 text-xs font-semibold uppercase tracking-[0.16em]">
            What is happening
          </p>
          <p className="text-foreground mt-3 text-sm leading-relaxed">{scenario.detail}</p>

          <div className="border-border bg-card mt-6 rounded-2xl border p-4">
            <p className="text-foreground flex items-center gap-2 text-xs font-semibold">
              <CheckCircle2 className="text-primary h-4 w-4" aria-hidden />
              Guardrails on every run
            </p>
            <ul className="text-muted-foreground mt-2 space-y-1.5 text-xs leading-relaxed">
              <li>· Nothing is sent, published, or paid without human review.</li>
              <li>· AI drafts cite the exact records they used.</li>
              <li>· Actions above the approval limit need a second approver.</li>
              <li>· Every decision is written to an immutable audit log.</li>
            </ul>
          </div>

          <p className="text-muted-foreground mt-5 text-[11px] leading-relaxed">
            This demo is simulated in your browser with sample data. It does not create records,
            send messages, publish posts, or move money.
          </p>
        </aside>
      </div>
    </div>
  );
}
