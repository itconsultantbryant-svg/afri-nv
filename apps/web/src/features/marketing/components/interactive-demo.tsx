"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  LayoutDashboard,
  Lightbulb,
  PhoneCall,
  RotateCcw,
  Sparkles,
  Star,
  Users,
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

const WORKSPACE_ITEMS = [
  { label: "Dashboard", icon: LayoutDashboard },
  { label: "Assistant", icon: Sparkles },
  { label: "CRM clients", icon: Users },
  { label: "Calls & feedback", icon: PhoneCall },
  { label: "Recommendations", icon: Lightbulb },
  { label: "Workflows", icon: Workflow },
  { label: "Knowledge", icon: BookOpen },
] as const;

const STEPS: DemoStep[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: LayoutDashboard,
    workspace: "Dashboard",
    title: "Start the day with one clear overview",
    prompt: "Good morning. What needs attention today?",
    answer:
      "You have 4 follow-ups due, 2 proposals waiting for replies, and 1 support message that needs a human. Novixa puts the next action beside every number.",
    detail:
      "The dashboard is not just charts: it connects pipeline value, overdue work, calls, feedback, and AI runs into one operating picture.",
    metrics: [
      { label: "Active leads", value: "18", note: "+4 this week" },
      { label: "Pipeline value", value: "$24,800", note: "6 open deals" },
      { label: "Calls logged", value: "12", note: "3 need follow-up" },
      { label: "Client rating", value: "4.8/5", note: "from 26 replies" },
    ],
    records: [
      { title: "BrightSoft Ltd", detail: "Proposal opened twice · no reply for 3 days", status: "Due today" },
      { title: "Harbor Academy", detail: "Onboarding call completed · send training dates", status: "Next step" },
      { title: "Maya Johnson", detail: "Asked for a smaller starter package", status: "Needs reply" },
    ],
    recommendation: "Start with BrightSoft: it has the highest value and the clearest buying signal.",
  },
  {
    id: "assistant",
    label: "Assistant",
    icon: Sparkles,
    workspace: "Assistant",
    title: "Ask for help using your own workspace",
    prompt: "Who should I contact first, and why?",
    answer:
      "Contact Maya at BrightSoft first. She viewed the proposal twice, asked about onboarding yesterday, and has not replied for 3 days. I drafted a polite check-in you can edit before sending.",
    detail:
      "The assistant explains its reasoning from records it can access—recent views, calls, feedback, and deal stage—so you are never asked to trust a black box.",
    metrics: [
      { label: "Buying signal", value: "High", note: "2 proposal views" },
      { label: "Time waiting", value: "3 days", note: "since last reply" },
      { label: "Deal stage", value: "Proposal", note: "$6,400 opportunity" },
      { label: "Draft ready", value: "Yes", note: "review before send" },
    ],
    records: [
      { title: "Maya Johnson · BrightSoft", detail: "Operations Manager · viewed proposal twice", status: "Call first" },
      { title: "Suggested opening", detail: "“I’ll keep this brief—would a 15-minute walkthrough help?”", status: "Draft" },
      { title: "Source", detail: "CRM activity + proposal view + latest call note", status: "Grounded" },
    ],
    recommendation: "Call before sending another email; Maya responded well to calls last time.",
  },
  {
    id: "crm",
    label: "CRM clients",
    icon: Users,
    workspace: "CRM clients",
    title: "Track every client, company, and next action",
    prompt: "Show me BrightSoft’s client details.",
    answer:
      "BrightSoft is a 14-person logistics company. Maya is the decision-maker, Daniel handles operations, and the $6,400 proposal is waiting on confirmation of the start date.",
    detail:
      "Companies, contacts, deals, notes, calls, and tasks stay connected. When someone changes, the whole client history is still one click away.",
    metrics: [
      { label: "Company", value: "BrightSoft", note: "Logistics · 14 staff" },
      { label: "Contacts", value: "2", note: "decision-maker + ops" },
      { label: "Open deal", value: "$6,400", note: "Proposal sent" },
      { label: "Last contact", value: "Yesterday", note: "discovery call" },
    ],
    records: [
      { title: "Maya Johnson", detail: "Founder / Operations Manager · budget holder", status: "Key contact" },
      { title: "Danielraid Mensah", detail: "Operations Lead · asked for training plan", status: "Champion" },
      { title: "Next action", detail: "Confirm start date and send revised proposal", status: "Due tomorrow" },
    ],
    recommendation: "Add Daniel to the next call—he asked three operational questions on the last call.",
  },
  {
    id: "feedback",
    label: "Calls & feedback",
    icon: PhoneCall,
    workspace: "Calls & feedback",
    title: "Log calls and learn from every reply",
    prompt: "What did clients say after their calls?",
    answer:
      "BrightSoft rated the last call 5/5 for clarity. Harbor Academy gave onboarding 3/5 because the training invitation arrived late. Novixa has created a support task for that complaint.",
    detail:
      "Call outcomes, notes, ratings, and comments become searchable client history instead of disappearing into notebooks or chat threads.",
    metrics: [
      { label: "Calls this week", value: "12", note: "9 positive outcomes" },
      { label: "Avg. rating", value: "4.8/5", note: "26 client replies" },
      { label: "Needs attention", value: "1", note: "slow onboarding invite" },
      { label: "Follow-ups set", value: "7", note: "with owners + dates" },
    ],
    records: [
      { title: "BrightSoft discovery call", detail: "“Clear pricing and a simple start”—Interested", status: "5/5" },
      { title: "Harbor Academy check-in", detail: "“Training invite arrived late”—route to support", status: "3/5" },
      { title: "Maya follow-up", detail: "Call outcome logged · reminder set for tomorrow", status: "Scheduled" },
    ],
    recommendation: "Apologize to Harbor Academy and send the training dates today; resolve this before asking for a testimonial.",
  },
  {
    id: "recommendations",
    label: "Recommendations",
    icon: Lightbulb,
    workspace: "Recommendations",
    title: "Get a sensible next best action, not just data",
    prompt: "What should I do next to grow this account?",
    answer:
      "Send Maya the revised proposal, include Daniel’s training plan, and offer the onboarding add-on. BrightSoft mentioned team training twice, which makes it a relevant—not random—upsell.",
    detail:
      "Novixa combines deal stage, call outcomes, feedback, and usage signals to explain why each recommendation is being made. You approve every message and price.",
    metrics: [
      { label: "Priority", value: "High", note: "value + engagement" },
      { label: "Best channel", value: "Call", note: "last call went well" },
      { label: "Add-on fit", value: "Strong", note: "training mentioned 2×" },
      { label: "Risk if ignored", value: "Medium", note: "silent for 3 days" },
    ],
    records: [
      { title: "Send revised proposal", detail: "Include start date and training sessions for Daniel’s team", status: "Do today" },
      { title: "Book kickoff options", detail: "Offer two dates inside the confirmation message", status: "Draft" },
      { title: "Protect the deal", detail: "Set a reminder before the proposal expires Friday", status: "Reminder" },
    ],
    recommendation: "Keep the recommendation human: one clear call, one revised proposal, no pressure sequence.",
  },
  {
    id: "automate",
    label: "Automate",
    icon: Workflow,
    workspace: "Workflows",
    title: "Turn good habits into repeatable workflows",
    prompt: "When a proposal is opened twice, remind me to call.",
    answer:
      "Workflow ready: proposal opened twice → create a call task → draft a personal check-in → assign the owner → notify your team. It stays paused until you publish it.",
    detail:
      "Use workflows for lead follow-up, overdue tasks, feedback recovery, and team notifications. Review the draft, then decide exactly when it runs.",
    metrics: [
      { label: "Trigger", value: "2 views", note: "proposal activity" },
      { label: "Action", value: "Call task", note: "owner assigned" },
      { label: "Draft", value: "Ready", note: "human approved" },
      { label: "Status", value: "Paused", note: "you publish it" },
    ],
    records: [
      { title: "Trigger", detail: "Client opens a proposal for the second time", status: "Start" },
      { title: "Prepare", detail: "Summarise client history and draft the check-in", status: "Assistant" },
      { title: "Notify", detail: "Assign the account owner and set a due time", status: "Team" },
    ],
    recommendation: "Start with this one workflow. It catches warm deals before they go cold.",
  },
  {
    id: "knowledge",
    label: "Knowledge",
    icon: BookOpen,
    workspace: "Knowledge",
    title: "Keep everyone aligned with the same answers",
    prompt: "Summarise our onboarding policy for a new client.",
    answer:
      "Onboarding takes five working days: kickoff call, workspace setup, data import, team training, and a 30-day check-in. Novixa cites the policy document it used.",
    detail:
      "Upload policies, SOPs, and service docs once. The team and assistant use the same source, and every answer can be traced back to the document.",
    metrics: [
      { label: "Source", value: "Policy v3", note: "updated this month" },
      { label: "Onboarding", value: "5 days", note: "kickoff to training" },
      { label: "Check-in", value: "Day 30", note: "automatic reminder" },
      { label: "Team access", value: "Shared", note: "role-based" },
    ],
    records: [
      { title: "Onboarding policy", detail: "Kickoff, setup, import, training, 30-day check-in", status: "Source" },
      { title: "Team summary", detail: "6 active leads · 2 proposals · 1 payment confirmation pending", status: "Synced" },
      { title: "Next handoff", detail: "Owner and due date attached to every open record", status: "Clear" },
    ],
    recommendation: "Invite your team after the trial starts so everyone sees the same client history from day one.",
  },
];

export function InteractiveDemo() {
  const [index, setIndex] = useState(0);
  const [completed, setCompleted] = useState(false);
  const started = useRef(false);
  const step = STEPS[index];
  const Icon = step.icon;
  const progress = useMemo(() => ((index + 1) / STEPS.length) * 100, [index]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    trackPublicEvent("demo_started", { source: "homepage" });
  }, []);

  function next() {
    trackPublicEvent("demo_step_completed", { step: index + 1, source: "homepage" });
    if (index === STEPS.length - 1) {
      setCompleted(true);
      trackPublicEvent("demo_completed", { source: "homepage" });
      return;
    }
    setIndex((value) => value + 1);
  }

  function reset() {
    setIndex(0);
    setCompleted(false);
  }

  return (
    <div className="overflow-hidden rounded-[2rem] border border-border/80 bg-card shadow-[0_24px_80px_-40px_rgba(30,41,59,0.4)]">
      <div className="flex flex-wrap items-center gap-2 border-b border-border bg-muted/80 px-4 py-3 sm:px-6">
        {STEPS.map((item, stepIndex) => {
          const StepIcon = item.icon;
          const active = stepIndex === index;
          const done = stepIndex < index || (completed && stepIndex === index);
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setCompleted(false);
                setIndex(stepIndex);
              }}
              className={cn(
                "focus-visible:ring-offset-background inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2",
                active
                  ? "bg-primary text-primary-foreground"
                  : done
                    ? "bg-accent text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
              aria-current={active ? "step" : undefined}
            >
              <StepIcon className="h-3.5 w-3.5" aria-hidden />
              {item.label}
            </button>
          );
        })}
        <span className="ml-auto text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
          Interactive demo · sample data
        </span>
      </div>

      <div className="grid gap-0 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="border-b border-border p-5 sm:p-7 lg:border-b-0 lg:border-r">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent text-primary">
              <Icon className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-primary">
                Step {index + 1} of {STEPS.length} · {step.workspace}
              </p>
              <h3 className="mt-1 text-lg font-semibold tracking-tight text-foreground">
                {step.title}
              </h3>
              <p className="sr-only" aria-live="polite">
                Step {index + 1} of {STEPS.length}: {step.title}
              </p>
            </div>
          </div>

          <div className="mt-5 space-y-3">
            <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-slate-900 px-4 py-3 text-sm text-white dark:bg-primary dark:text-primary-foreground">
              {step.prompt}
            </div>
            <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-border bg-accent px-4 py-3 text-sm leading-relaxed text-foreground">
              {completed && index === STEPS.length - 1 ? (
                <span className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
                  Demo complete. Create a workspace to try this with your own clients, calls, and
                  feedback.
                </span>
              ) : (
                step.answer
              )}
            </div>
          </div>

          <div className="mt-6 grid grid-cols-2 gap-3 xl:grid-cols-4" aria-label={`${step.workspace} sample metrics`}>
            {step.metrics.map((metric) => (
              <div key={metric.label} className="rounded-2xl border border-border bg-card p-3.5">
                <p className="text-[11px] font-medium text-muted-foreground">{metric.label}</p>
                <p className="mt-1 text-xl font-semibold tracking-tight text-foreground">
                  {metric.value}
                </p>
                <p className="mt-1 text-[11px] text-muted-foreground">{metric.note}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-2" aria-label={`${step.workspace} sample records`}>
            {step.records.map((record) => (
              <div
                key={record.title}
                className="flex items-start justify-between gap-3 rounded-2xl border border-border bg-card px-4 py-3"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-foreground">{record.title}</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                    {record.detail}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-accent px-2 py-1 text-[10px] font-semibold text-primary">
                  {record.status}
                </span>
              </div>
            ))}
          </div>

          {step.recommendation ? (
            <div className="mt-4 flex items-start gap-3 rounded-2xl border border-border bg-accent p-4">
              <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
              <p className="text-xs leading-relaxed text-foreground">
                <span className="font-semibold">Recommended next step:</span> {step.recommendation}
              </p>
            </div>
          ) : null}

          <div className="mt-6 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setCompleted(false);
                setIndex((value) => Math.max(0, value - 1));
              }}
              disabled={index === 0}
              className="inline-flex h-10 items-center gap-1.5 rounded-full border border-border bg-card px-4 text-sm font-medium text-foreground transition hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden />
              Back
            </button>
            <button
              type="button"
              onClick={completed ? reset : next}
              className="inline-flex h-10 items-center gap-1.5 rounded-full bg-primary px-4 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2"
            >
              {completed ? (
                <>
                  <RotateCcw className="h-4 w-4" aria-hidden />
                  Restart demo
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
                  className="inline-flex h-10 items-center gap-1.5 rounded-full bg-slate-900 px-4 text-sm font-semibold text-white transition hover:bg-slate-800 dark:bg-card dark:text-foreground dark:hover:bg-muted"
                >
                  Start free trial
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </Link>
                <Link
                  href="/#setup"
                  className="inline-flex h-10 items-center gap-1.5 rounded-full border border-border bg-card px-4 text-sm font-semibold text-foreground transition hover:bg-muted"
                >
                  Request setup
                </Link>
              </>
            ) : null}
            <span className="ml-auto text-xs text-muted-foreground" aria-live="polite">
              {Math.round(progress)}% through
            </span>
          </div>
          <div
            className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted"
            role="progressbar"
            aria-label="Demo progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={completed ? 100 : Math.round(progress)}
          >
            <div
              className="h-full rounded-full bg-primary transition-all duration-300 motion-reduce:transition-none"
              style={{ width: `${completed ? 100 : progress}%` }}
            />
          </div>
        </div>

        <aside className="bg-muted/60 p-5 sm:p-7">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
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
                      ? "bg-card font-semibold text-foreground shadow-sm"
                      : "text-muted-foreground",
                  )}
                  aria-current={active ? "step" : undefined}
                >
                  <ItemIcon className={cn("h-4 w-4", active && "text-primary")} aria-hidden />
                  {item.label}
                  {active ? (
                    <span className="ml-auto rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-primary">
                      Viewing
                    </span>
                  ) : null}
                </div>
              );
            })}
          </nav>

          <p className="mt-6 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
            What is happening
          </p>
          <p className="mt-3 text-sm leading-relaxed text-foreground">{step.detail}</p>

          <div className="mt-6 rounded-2xl border border-border bg-card p-4">
            <p className="flex items-center gap-2 text-xs font-semibold text-foreground">
              <CalendarClock className="h-4 w-4 text-primary" aria-hidden />
              Built for careful teams
            </p>
            <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-muted-foreground">
              <li>· Nothing is sent without your review.</li>
              <li>· Calls and feedback stay attached to the client.</li>
              <li>· Recommendations explain their source.</li>
              <li>· You can pause any workflow instantly.</li>
            </ul>
          </div>

          <div className="mt-4 flex items-center gap-2 rounded-2xl border border-border bg-card p-4 text-xs leading-relaxed text-muted-foreground">
            <Star className="h-4 w-4 shrink-0 text-primary" aria-hidden />
            <span>
              Sample story: BrightSoft’s proposal, call outcome, and 5/5 feedback drive one clear
              recommendation.
            </span>
          </div>

          <p className="mt-5 text-[11px] leading-relaxed text-muted-foreground">
            This demo is simulated in your browser. It does not create records, send messages, or
            charge anyone. Sign in or request assisted setup to use your own data.
          </p>
        </aside>
      </div>
    </div>
  );
}
