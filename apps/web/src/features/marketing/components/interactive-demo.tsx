"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  MessageSquare,
  RotateCcw,
  Users,
  Workflow,
} from "lucide-react";
import { trackPublicEvent } from "@/lib/public-analytics";

type DemoStep = {
  id: string;
  label: string;
  icon: typeof MessageSquare;
  title: string;
  prompt: string;
  answer: string;
  meta: string[];
  detail: string;
};

const STEPS: DemoStep[] = [
  {
    id: "ask",
    label: "Ask",
    icon: MessageSquare,
    title: "Ask the assistant what needs attention",
    prompt: "What should I follow up on today?",
    answer:
      "3 client conversations are waiting. Two need a quote and one asked about onboarding. I drafted a short reply for each.",
    meta: ["Assistant", "Sample data"],
    detail: "Novixa reads the workspace context it is allowed to use — never your whole drive.",
  },
  {
    id: "ground",
    label: "Ground",
    icon: BookOpen,
    title: "Answer with your own knowledge",
    prompt: "Summarise our onboarding policy for a new client.",
    answer:
      "Onboarding takes 5 working days: kickoff call, workspace setup, data import, team training, and a 30-day check-in.",
    meta: ["Knowledge base", "Grounded answer"],
    detail: "Upload policies, SOPs, or service docs. Answers cite the source you can open.",
  },
  {
    id: "automate",
    label: "Automate",
    icon: Workflow,
    title: "Turn the next step into a workflow",
    prompt: "Create a follow-up when a new lead comes in.",
    answer:
      "Workflow ready: when a lead is created → wait 24 hours → draft a follow-up → assign the owner → notify the team.",
    meta: ["Workflow Studio", "Runs locally in this demo"],
    detail: "Review, publish, and pause workflows. Nothing runs until you turn it on.",
  },
  {
    id: "sync",
    label: "Sync",
    icon: Users,
    title: "Keep the team aligned",
    prompt: "Show me the pipeline for this week.",
    answer:
      "6 active leads, 2 proposals out, 1 waiting on payment confirmation. The owner and next action are attached to every record.",
    meta: ["CRM", "Support", "Sample data"],
    detail: "Pipeline, conversations, and follow-ups live in one workspace your team can share.",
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
    <div className="overflow-hidden rounded-[2rem] border border-slate-200/80 bg-white shadow-[0_24px_80px_-40px_rgba(30,41,59,0.4)]">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50/80 px-4 py-3 sm:px-6">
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
              className={`focus-visible:ring-offset-background inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 ${
                active
                  ? "bg-indigo-600 text-white"
                  : done
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-500 hover:bg-slate-100 hover:text-slate-700"
              }`}
              aria-current={active ? "step" : undefined}
            >
              <StepIcon className="h-3.5 w-3.5" aria-hidden />
              {item.label}
            </button>
          );
        })}
        <span className="ml-auto text-[11px] font-medium uppercase tracking-wide text-slate-500">
          Interactive demo · sample data
        </span>
      </div>

      <div className="grid gap-0 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="border-b border-slate-100 p-5 sm:p-7 lg:border-b-0 lg:border-r">
          <div className="flex items-start gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
              <Icon className="h-5 w-5" aria-hidden />
            </span>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
                Step {index + 1} of {STEPS.length}
              </p>
              <h3 className="mt-1 text-lg font-semibold tracking-tight text-slate-900">
                {step.title}
              </h3>
              <p className="sr-only" aria-live="polite">
                Step {index + 1} of {STEPS.length}: {step.title}
              </p>
            </div>
          </div>

          <div className="mt-5 space-y-3">
            <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-slate-900 px-4 py-3 text-sm text-white">
              {step.prompt}
            </div>
            <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-indigo-100 bg-indigo-50/70 px-4 py-3 text-sm leading-relaxed text-slate-800">
              {completed && index === STEPS.length - 1 ? (
                <span className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-indigo-600" aria-hidden />
                  Demo complete. Create a workspace to try this with your own data.
                </span>
              ) : (
                step.answer
              )}
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setCompleted(false);
                setIndex((value) => Math.max(0, value - 1));
              }}
              disabled={index === 0}
              className="inline-flex h-10 items-center gap-1.5 rounded-full border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden />
              Back
            </button>
            <button
              type="button"
              onClick={completed ? reset : next}
              className="inline-flex h-10 items-center gap-1.5 rounded-full bg-indigo-600 px-4 text-sm font-semibold text-white transition hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
            >
              {completed ? (
                <>
                  <RotateCcw className="h-4 w-4" aria-hidden />
                  Restart demo
                </>
              ) : index === STEPS.length - 1 ? (
                <>Finish</>
              ) : (
                <>
                  Next step
                  <ArrowRight className="h-4 w-4" aria-hidden />
                </>
              )}
            </button>
            <span className="ml-auto text-xs text-slate-500" aria-live="polite">
              {Math.round(progress)}% through
            </span>
          </div>
          <div
            className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100"
            role="progressbar"
            aria-label="Demo progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={completed ? 100 : Math.round(progress)}
          >
            <div
              className="h-full rounded-full bg-indigo-600 transition-all duration-300 motion-reduce:transition-none"
              style={{ width: `${completed ? 100 : progress}%` }}
            />
          </div>
        </div>

        <aside className="bg-slate-50/60 p-5 sm:p-7">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
            What is happening
          </p>
          <p className="mt-3 text-sm leading-relaxed text-slate-700">{step.detail}</p>
          <div className="mt-5 flex flex-wrap gap-2">
            {step.meta.map((label) => (
              <span
                key={label}
                className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-600"
              >
                {label}
              </span>
            ))}
          </div>
          <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-4">
            <p className="text-xs font-semibold text-slate-900">Built for careful teams</p>
            <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-slate-600">
              <li>· Nothing is sent without your review.</li>
              <li>· AI answers cite workspace knowledge.</li>
              <li>· You can pause any workflow instantly.</li>
            </ul>
          </div>
          <p className="mt-5 text-[11px] leading-relaxed text-slate-600">
            This demo is simulated in your browser. It does not create records, send messages, or
            charge anyone.
          </p>
        </aside>
      </div>
    </div>
  );
}
