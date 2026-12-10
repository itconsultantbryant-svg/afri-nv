"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Bot,
  CalendarClock,
  CheckCircle2,
  LayoutDashboard,
  Lightbulb,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Star,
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
  icon: LucideIcon;
  workspace: string;
  title: string;
  prompt: string;
  answer: string;
  detail: string;
  metrics: DemoMetric[];
  records: DemoRecord[];
  recommendation?: string;
};

const AUTOPLAY_MS = 7000;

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

const STEPS: DemoStep[] = [
  {
    id: "command",
    label: "Command Center",
    icon: LayoutDashboard,
    workspace: "Command Center",
    title: "Start the day with one clear operating picture",
    prompt: "Good morning. What needs attention today?",
    answer:
      "Three things need you: a $2,400 vendor payment waiting for approval, two overdue client follow-ups, and this month's budget draft from your Finance AI employee. Everything else is already handled and logged.",
    detail:
      "The Command Center routes each request to the right AI employee, pulls live records from finance, CRM, and workflows, and shows only the decisions a human should make.",
    metrics: [
      { label: "AI employees online", value: "8", note: "across 6 departments" },
      { label: "Tasks cleared today", value: "14", note: "with evidence attached" },
      { label: "Waiting on you", value: "3", note: "approvals + follow-ups" },
      { label: "Cash position", value: "$48,200", note: "updated from ledger" },
    ],
    records: [
      {
        title: "Finance Agent · budget draft",
        detail: "Prepared October budget from last quarter actuals · 3 overspend flags",
        status: "Ready",
      },
      {
        title: "Vendor payment · $2,400",
        detail: "Above the $1,000 auto-approval limit · maker-checker required",
        status: "Awaiting you",
      },
      {
        title: "BrightSoft follow-up",
        detail: "Proposal viewed twice · no reply for 3 days · draft ready",
        status: "Due today",
      },
    ],
    recommendation:
      "Clear the approval queue first. Everything else can run while you review the budget draft.",
  },
  {
    id: "employees",
    label: "AI Employees",
    icon: Bot,
    workspace: "AI Employees",
    title: "AI employees that own real work, not just chat",
    prompt: "Prepare this month's budget and flag any overspending.",
    answer:
      "Finance Agent drafted the budget from actual income and expenses, flagged software spend at 18% over plan, and sent the draft to Approvals. No numbers were invented — each line links to a posted transaction.",
    detail:
      "Each AI employee has a role, a department, a playbook, and scoped tools. They show the records they used, ask when information is missing, and hand sensitive actions to a human.",
    metrics: [
      { label: "Employees hired", value: "8", note: "finance, sales, support…" },
      { label: "Tasks this week", value: "62", note: "48 completed, 14 open" },
      { label: "Evidence attached", value: "100%", note: "no ungrounded claims" },
      { label: "Sensitive actions", value: "Routed", note: "to human approval" },
    ],
    records: [
      {
        title: "Finance Agent",
        detail: "Budget draft · 3 overspend flags · source: chart of accounts + ledger",
        status: "Working",
      },
      {
        title: "Sales Agent",
        detail: "Ranked 6 warm deals by buying signal and drafted next steps",
        status: "Complete",
      },
      {
        title: "Support Agent",
        detail: "Triaged 9 conversations · escalated 1 refund request to you",
        status: "Escalated",
      },
    ],
    recommendation:
      "Give each employee one measurable goal. Novixa tracks progress and escalates when a target is at risk.",
  },
  {
    id: "finance",
    label: "Finance",
    icon: Wallet,
    workspace: "Finance",
    title: "Run the money with real records and double-entry books",
    prompt: "How is cash flow this month, and where are we overspending?",
    answer:
      "Cash in is $61,400 and cash out is $43,900, leaving $17,500 net. Software is $1,850 over budget and travel is $600 over. Two invoices worth $5,200 are overdue; I prepared reminders for approval.",
    detail:
      "Income, expenses, budgets, bills, invoices, petty cash, reconciliation, and statements share one double-entry ledger. Posted transactions are immutable and every change is audited.",
    metrics: [
      { label: "Cash in", value: "$61,400", note: "this month" },
      { label: "Cash out", value: "$43,900", note: "this month" },
      { label: "Net cash flow", value: "+$17,500", note: "vs. $12,100 last month" },
      { label: "Overdue AR", value: "$5,200", note: "2 invoices" },
    ],
    records: [
      {
        title: "Software · $1,850 over",
        detail: "Subscriptions renewed early · move to next month or trim seats",
        status: "Over budget",
      },
      {
        title: "Invoice #1042 · $3,200",
        detail: "18 days overdue · reminder drafted for your approval",
        status: "Collect",
      },
      {
        title: "Bank reconciliation",
        detail: "42 of 44 lines matched automatically · 2 need a receipt",
        status: "96% matched",
      },
    ],
    recommendation:
      "Approve the two payment reminders today; they cover 30% of this month's remaining receivables.",
  },
  {
    id: "approvals",
    label: "Approvals",
    icon: ShieldCheck,
    workspace: "Approvals",
    title: "Humans stay in control of sensitive actions",
    prompt: "Pay the $2,400 vendor bill from petty cash.",
    answer:
      "I can prepare the payment, but I cannot release it. This bill is above the $1,000 limit, so it needs a second approver. I created the request with the bill, ledger entry, and budget check attached.",
    detail:
      "Approval limits, maker-checker rules, and role permissions are enforced in the API — not just hidden in the UI. Payments are never simulated, and the audit log records who approved what and when.",
    metrics: [
      { label: "Pending approvals", value: "2", note: "payment + budget" },
      { label: "Approved this week", value: "11", note: "avg. 4h to clear" },
      { label: "Auto-approve limit", value: "$1,000", note: "per transaction" },
      { label: "Audit coverage", value: "100%", note: "immutable log" },
    ],
    records: [
      {
        title: "Vendor bill · $2,400",
        detail: "Requires a second approver · budget and ledger attached",
        status: "Pending",
      },
      {
        title: "October budget",
        detail: "Prepared by Finance Agent · awaiting owner sign-off",
        status: "Pending",
      },
      {
        title: "Petty cash top-up · $300",
        detail: "Within limit · approved by John · logged at 09:42 UTC",
        status: "Approved",
      },
    ],
    recommendation:
      "Keep the $1,000 limit. It clears routine spend fast while protecting larger payments.",
  },
  {
    id: "crm",
    label: "CRM clients",
    icon: Users,
    workspace: "CRM clients",
    title: "Every client, deal, and next action in one place",
    prompt: "Who should I contact first, and why?",
    answer:
      "Contact Maya at BrightSoft first. She viewed the proposal twice, asked about onboarding yesterday, and has not replied for 3 days. I drafted a short check-in you can edit before sending.",
    detail:
      "Companies, contacts, deals, calls, feedback, and tasks stay connected. The assistant explains the records behind each recommendation instead of asking you to trust a black box.",
    metrics: [
      { label: "Active leads", value: "18", note: "+4 this week" },
      { label: "Pipeline value", value: "$24,800", note: "6 open deals" },
      { label: "Buying signal", value: "High", note: "2 proposal views" },
      { label: "Draft ready", value: "Yes", note: "review before send" },
    ],
    records: [
      {
        title: "Maya Johnson · BrightSoft",
        detail: "Operations Manager · viewed proposal twice · budget holder",
        status: "Call first",
      },
      {
        title: "Suggested opening",
        detail: "“I'll keep this brief — would a 15-minute walkthrough help?”",
        status: "Draft",
      },
      {
        title: "Source",
        detail: "CRM activity + proposal view + latest call note",
        status: "Grounded",
      },
    ],
    recommendation: "Call before sending another email; Maya responded well to calls last time.",
  },
  {
    id: "workflows",
    label: "Workflows",
    icon: Workflow,
    workspace: "Workflows",
    title: "Turn good habits into repeatable, auditable workflows",
    prompt: "When an invoice is 7 days overdue, remind the client and tell me.",
    answer:
      "Workflow ready: invoice 7 days overdue → draft a polite reminder → attach the invoice and ledger reference → request your approval → notify the account owner. It stays paused until you publish it.",
    detail:
      "Use workflows for lead follow-up, collections, budget checks, and team notifications. Every run is logged so you can see what happened, what it cost, and who approved it.",
    metrics: [
      { label: "Trigger", value: "7 days overdue", note: "any open invoice" },
      { label: "Action", value: "Draft + remind", note: "approval required" },
      { label: "Time saved", value: "~6 h/mo", note: "on collections alone" },
      { label: "Status", value: "Paused", note: "you publish it" },
    ],
    records: [
      {
        title: "Trigger",
        detail: "Invoice remains unpaid 7 days after its due date",
        status: "Start",
      },
      {
        title: "Prepare",
        detail: "Attach invoice, ledger entry, and prior reminder history",
        status: "Assistant",
      },
      {
        title: "Notify",
        detail: "Request approval, then inform the account owner",
        status: "Team",
      },
    ],
    recommendation:
      "Start with one collections workflow. It recovers cash without adding pressure on your team.",
  },
  {
    id: "goals",
    label: "Goals",
    icon: Target,
    workspace: "Goals",
    title: "Measure outcomes, not just activity",
    prompt: "Where are we against our quarterly goals?",
    answer:
      "Revenue is at 72% of the Q4 target with 6 weeks left. Collections improved 18% since reminders went live, and admin time is down about 9 hours per week. One goal — new client onboarding under 5 days — is at risk.",
    detail:
      "Goals connect to the records that move them: invoices, deals, tasks, and workflows. Novixa shows the gap and the next action instead of a static progress bar.",
    metrics: [
      { label: "Revenue goal", value: "72%", note: "$36k of $50k" },
      { label: "Admin time saved", value: "~9 h/wk", note: "across the team" },
      { label: "Collections", value: "+18%", note: "since automation" },
      { label: "At-risk goals", value: "1", note: "onboarding speed" },
    ],
    records: [
      {
        title: "Grow revenue to $50k",
        detail: "On track · 6 open deals · next action: 2 proposals to send",
        status: "72%",
      },
      {
        title: "Cut admin time by 10 hours",
        detail: "On track · workflows saved ~9 hours this week",
        status: "90%",
      },
      {
        title: "Onboard clients in under 5 days",
        detail: "At risk · two kickoffs slipped · assign an owner",
        status: "At risk",
      },
    ],
    recommendation: "Ask the Operations AI employee to own onboarding speed and report weekly.",
  },
];

export function InteractiveDemo() {
  const [index, setIndex] = useState(0);
  const [completed, setCompleted] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [pausedByUser, setPausedByUser] = useState(false);
  const [interacting, setInteracting] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const started = useRef(false);
  const step = STEPS[index];
  const Icon = step.icon;
  const progress = useMemo(() => ((index + 1) / STEPS.length) * 100, [index]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    trackPublicEvent("demo_started", { source: "homepage" });
  }, []);

  // Respect reduced-motion preferences: never autoplay for those users.
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return;
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => {
      setReducedMotion(query.matches);
      if (query.matches) setPlaying(false);
    };
    sync();
    query.addEventListener?.("change", sync);
    return () => query.removeEventListener?.("change", sync);
  }, []);

  // Start autoplay once on mount when motion is allowed.
  useEffect(() => {
    if (reducedMotion || pausedByUser || completed) return;
    setPlaying(true);
  }, [reducedMotion, pausedByUser, completed]);

  // Advance the story automatically while playing and not being interacted with.
  useEffect(() => {
    if (!playing || interacting || completed) return;
    const timer = window.setTimeout(() => {
      trackPublicEvent("demo_step_completed", { step: index + 1, source: "homepage" });
      if (index >= STEPS.length - 1) {
        setCompleted(true);
        setPlaying(false);
        trackPublicEvent("demo_completed", { source: "homepage" });
        return;
      }
      setIndex((value) => value + 1);
    }, AUTOPLAY_MS);
    return () => window.clearTimeout(timer);
  }, [playing, interacting, completed, index]);

  function pauseByUser() {
    setPlaying(false);
    setPausedByUser(true);
  }

  function goToStep(stepIndex: number) {
    pauseByUser();
    setCompleted(false);
    setIndex(stepIndex);
  }

  function next() {
    pauseByUser();
    trackPublicEvent("demo_step_completed", { step: index + 1, source: "homepage" });
    if (index === STEPS.length - 1) {
      setCompleted(true);
      trackPublicEvent("demo_completed", { source: "homepage" });
      return;
    }
    setIndex((value) => value + 1);
  }

  function back() {
    pauseByUser();
    setCompleted(false);
    setIndex((value) => Math.max(0, value - 1));
  }

  function reset() {
    setIndex(0);
    setCompleted(false);
    setPausedByUser(false);
    if (!reducedMotion) setPlaying(true);
  }

  function toggleAutoplay() {
    if (completed) {
      reset();
      return;
    }
    setPlaying((value) => !value);
    setPausedByUser(false);
  }

  return (
    <div
      className="border-border/80 bg-card overflow-hidden rounded-[2rem] border shadow-[0_24px_80px_-40px_rgba(30,41,59,0.4)]"
      onMouseEnter={() => setInteracting(true)}
      onMouseLeave={() => setInteracting(false)}
      onFocusCapture={() => setInteracting(true)}
      onBlurCapture={() => setInteracting(false)}
    >
      <div className="border-border bg-muted/80 flex flex-wrap items-center gap-2 border-b px-4 py-3 sm:px-6">
        {STEPS.map((item, stepIndex) => {
          const StepIcon = item.icon;
          const active = stepIndex === index;
          const done = stepIndex < index || (completed && stepIndex === index);
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => goToStep(stepIndex)}
              className={cn(
                "focus-visible:ring-offset-background focus-visible:ring-primary inline-flex items-center gap-1.5 rounded-full px-2.5 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
                active
                  ? "bg-primary text-primary-foreground"
                  : done
                    ? "bg-accent text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
              aria-current={active ? "step" : undefined}
            >
              <StepIcon className="h-3.5 w-3.5" aria-hidden />
              <span className="hidden sm:inline">{item.label}</span>
            </button>
          );
        })}
        <div className="ml-auto flex items-center gap-2">
          <button
            type="button"
            onClick={toggleAutoplay}
            className="border-border bg-card text-foreground hover:bg-muted focus-visible:ring-primary inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition focus-visible:outline-none focus-visible:ring-2"
            aria-pressed={playing && !completed}
            aria-label={playing ? "Pause demo autoplay" : "Play demo autoplay"}
          >
            {playing && !completed ? (
              <Pause className="h-3 w-3" aria-hidden />
            ) : (
              <Play className="h-3 w-3" aria-hidden />
            )}
            {playing && !completed ? "Autoplay on" : "Autoplay off"}
          </button>
          <span className="text-muted-foreground hidden text-[11px] font-medium uppercase tracking-wide sm:inline">
            Sample data
          </span>
        </div>
      </div>

      <div className="bg-muted h-0.5 w-full" aria-hidden>
        {playing && !completed ? (
          <div
            key={index}
            className="animate-demo-progress bg-primary h-full motion-reduce:hidden"
            style={{
              animationDuration: `${AUTOPLAY_MS}ms`,
              animationPlayState: interacting ? "paused" : "running",
            }}
          />
        ) : null}
      </div>

      <div className="grid gap-0 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="border-border border-b p-5 sm:p-7 lg:border-b-0 lg:border-r">
          <div className="flex items-start gap-3">
            <span className="bg-accent text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl">
              <Icon className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <p className="text-primary text-xs font-semibold uppercase tracking-[0.16em]">
                Step {index + 1} of {STEPS.length} · {step.workspace}
              </p>
              <h3 className="text-foreground mt-1 text-lg font-semibold tracking-tight">
                {step.title}
              </h3>
              <p className="sr-only" aria-live="polite">
                Step {index + 1} of {STEPS.length}: {step.title}
              </p>
            </div>
          </div>

          <div className="mt-5 space-y-3">
            <div className="dark:bg-primary dark:text-primary-foreground ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-slate-900 px-4 py-3 text-sm text-white">
              {step.prompt}
            </div>
            <div className="border-border bg-accent text-foreground max-w-[92%] rounded-2xl rounded-bl-md border px-4 py-3 text-sm leading-relaxed">
              {completed && index === STEPS.length - 1 ? (
                <span className="flex items-start gap-2">
                  <CheckCircle2 className="text-primary mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                  Demo complete. Create a workspace to run this with your own finance, clients, and
                  AI employees — free for 30 days.
                </span>
              ) : (
                step.answer
              )}
            </div>
          </div>

          <div
            className="mt-6 grid grid-cols-2 gap-3 xl:grid-cols-4"
            aria-label={`${step.workspace} sample metrics`}
          >
            {step.metrics.map((metric) => (
              <div key={metric.label} className="border-border bg-card rounded-2xl border p-3.5">
                <p className="text-muted-foreground text-[11px] font-medium">{metric.label}</p>
                <p className="text-foreground mt-1 text-xl font-semibold tracking-tight">
                  {metric.value}
                </p>
                <p className="text-muted-foreground mt-1 text-[11px]">{metric.note}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-2" aria-label={`${step.workspace} sample records`}>
            {step.records.map((record) => (
              <div
                key={record.title}
                className="border-border bg-card flex items-start justify-between gap-3 rounded-2xl border px-4 py-3"
              >
                <div className="min-w-0">
                  <p className="text-foreground truncate text-sm font-semibold">{record.title}</p>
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
              disabled={index === 0}
              className="border-border bg-card text-foreground hover:bg-muted focus-visible:ring-primary inline-flex h-10 items-center gap-1.5 rounded-full border px-4 text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden />
              Back
            </button>
            <button
              type="button"
              onClick={completed ? reset : next}
              className="bg-primary text-primary-foreground hover:bg-primary/90 focus-visible:ring-primary inline-flex h-10 items-center gap-1.5 rounded-full px-4 text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2"
            >
              {completed ? (
                <>
                  <RotateCcw className="h-4 w-4" aria-hidden />
                  Replay demo
                </>
              ) : index === STEPS.length - 1 ? (
                <>Finish demo</>
              ) : (
                <>
                  Next step
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </>
              )}
            </button>
            {completed ? (
              <>
                <Link
                  href={ROUTES.register}
                  className="dark:bg-card dark:text-foreground dark:hover:bg-muted inline-flex h-10 items-center gap-1.5 rounded-full bg-slate-900 px-4 text-sm font-semibold text-white transition hover:bg-slate-800"
                >
                  Start 30-day trial
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </Link>
                <Link
                  href="/#setup"
                  className="border-border bg-card text-foreground hover:bg-muted inline-flex h-10 items-center gap-1.5 rounded-full border px-4 text-sm font-semibold transition"
                >
                  Request setup
                </Link>
              </>
            ) : null}
            <span className="text-muted-foreground ml-auto text-xs" aria-live="polite">
              {Math.round(progress)}% through
            </span>
          </div>
          <div
            className="bg-muted mt-3 h-1.5 overflow-hidden rounded-full"
            role="progressbar"
            aria-label="Demo progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={completed ? 100 : Math.round(progress)}
          >
            <div
              className="bg-primary h-full rounded-full transition-all duration-300 motion-reduce:transition-none"
              style={{ width: `${completed ? 100 : progress}%` }}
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
              const active = item.label === step.workspace;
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
          <p className="text-foreground mt-3 text-sm leading-relaxed">{step.detail}</p>

          <div className="border-border bg-card mt-6 rounded-2xl border p-4">
            <p className="text-foreground flex items-center gap-2 text-xs font-semibold">
              <CalendarClock className="text-primary h-4 w-4" aria-hidden />
              Built for careful teams
            </p>
            <ul className="text-muted-foreground mt-2 space-y-1.5 text-xs leading-relaxed">
              <li>· Nothing is sent or paid without your review.</li>
              <li>· AI employees cite the records they used.</li>
              <li>· Sensitive actions need a second approver.</li>
              <li>· You can pause any workflow instantly.</li>
            </ul>
          </div>

          <div className="border-border bg-card text-muted-foreground mt-4 flex items-center gap-2 rounded-2xl border p-4 text-xs leading-relaxed">
            <Star className="text-primary h-4 w-4 shrink-0" aria-hidden />
            <span>
              Sample story: one vendor bill, a budget draft, and two overdue invoices show how
              Novixa clears admin work while keeping a human in control.
            </span>
          </div>

          <p className="text-muted-foreground mt-5 text-[11px] leading-relaxed">
            This demo is simulated in your browser. It does not create records, send messages, or
            move money. Sign in or request assisted setup to use your own data.
          </p>
        </aside>
      </div>
    </div>
  );
}
