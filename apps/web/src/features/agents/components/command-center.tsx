"use client";

import { useState } from "react";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeSanitize from "rehype-sanitize";
import {
  Activity,
  Bot,
  CheckCircle2,
  Clock,
  Loader2,
  Play,
  Radar,
  Send,
  ShieldCheck,
  Sparkles,
  Workflow,
  XCircle,
} from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useActivity,
  useDecideTask,
  useExecuteTask,
  useSendCommand,
  useTasks,
} from "@/features/agents/hooks/use-agent-workspace";
import { VoiceInputButton } from "@/features/assistant/components/voice-input-button";
import type { CommandMode, CommandResult } from "@/features/agents/types/workspace";
import { StatusPill, humanize } from "@/features/finance/components/finance-ui";
import { ROUTES } from "@/lib/constants";
import { cn } from "@/lib/utils/cn";

const MODES: {
  id: CommandMode;
  label: string;
  hint: string;
  icon: typeof Sparkles;
}[] = [
  { id: "auto", label: "Auto", hint: "Route automatically", icon: Sparkles },
  { id: "ask", label: "Ask", hint: "Read-only answers", icon: Bot },
  { id: "analyze", label: "Analyze", hint: "Read-only analysis", icon: Activity },
  { id: "create", label: "Create", hint: "Draft records", icon: Workflow },
  { id: "execute", label: "Execute", hint: "Run with approvals", icon: Play },
  { id: "automate", label: "Automate", hint: "Draft a workflow", icon: Workflow },
];

const SUGGESTIONS: Record<CommandMode, string[]> = {
  auto: [
    "Review this month's finances",
    "Show overdue invoices",
    "Summarize open tasks by department",
    "What is my inventory risk?",
  ],
  ask: ["What is my cash position?", "Show overdue invoices", "What are my pending approvals?"],
  analyze: [
    "Analyze this month's expenses",
    "Review unpaid invoices",
    "Summarize open tasks by department",
  ],
  create: [
    "Create an invoice for Acme 1200 due in 14 days",
    "Prepare a budget of 10000 for operations",
    "Record a 500 rent expense",
  ],
  execute: ["Record a 500 rent expense", "Create a task to follow up Acme tomorrow"],
  automate: [
    "When an expense is above 200, send it to the department head for approval",
    "When an invoice is overdue, notify finance",
  ],
};

type Turn = { id: string; prompt: string; mode: CommandMode; result: CommandResult };

export function CommandCenter() {
  const [prompt, setPrompt] = useState("");
  const [mode, setMode] = useState<CommandMode>("auto");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [confirming, setConfirming] = useState<{
    taskId: string;
    decision: "approve" | "reject";
  } | null>(null);
  const sendCommand = useSendCommand();
  const tasks = useTasks();
  const activity = useActivity({ limit: 20 });
  const executeTask = useExecuteTask();
  const decideTask = useDecideTask();

  function submit(message?: string) {
    const text = (message ?? prompt).trim();
    if (!text) return;
    const id = `${Date.now()}`;
    setPrompt("");
    sendCommand.mutate(
      { message: text, mode },
      {
        onSuccess: (result) => {
          setTurns((prev) => [{ id, prompt: text, mode, result }, ...prev]);
        },
      },
    );
  }

  // Reopen a past command from the activity timeline: restore its instruction
  // and stored result into the transcript so the user can continue from there.
  function reopenActivity(item: NonNullable<typeof activity.data>[number]) {
    const task = (tasks.data ?? []).find((t) => t.id === item.task_id);
    if (task) {
      const result: CommandResult = {
        task_id: task.id,
        activity_id: item.id,
        mode: item.mode,
        status: task.status,
        answer: task.result || item.summary || "",
        error: task.error || "",
        department: task.department,
        agent: task.agent,
        requires_approval: Boolean(task.requires_approval),
        metadata: task.metadata ?? {},
        execution_log: task.execution_log ?? [],
        created_at: item.created_at,
      };
      setTurns((prev) =>
        prev.some((t) => t.result.task_id === task.id)
          ? prev
          : [
              { id: `reopen-${task.id}`, prompt: item.instruction, mode: item.mode, result },
              ...prev,
            ],
      );
    }
    setPrompt(item.instruction);
  }

  function confirmDecision() {
    if (!confirming) return;
    decideTask.mutate(
      { taskId: confirming.taskId, decision: confirming.decision },
      { onSettled: () => setConfirming(null) },
    );
  }

  const awaiting = (tasks.data ?? []).filter((task) => task.status === "awaiting_approval");
  const active = (tasks.data ?? []).filter((task) =>
    ["pending", "assigned", "in_progress"].includes(task.status),
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Command Center"
        description="One control plane for your AI workforce. Choose a mode, give instructions in plain language, and every sensitive action stays gated by human approval."
        actions={
          <Badge variant="outline" className="gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" /> Human-in-the-loop
          </Badge>
        }
      />

      <div className="border-border bg-card flex flex-wrap gap-1.5 rounded-xl border p-1.5">
        {MODES.map((item) => {
          const Icon = item.icon;
          const activeMode = mode === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setMode(item.id)}
              title={item.hint}
              className={cn(
                "flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                activeMode
                  ? "bg-primary text-primary-foreground shadow-sm"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
        <span className="text-muted-foreground ml-auto hidden items-center px-2 text-xs sm:flex">
          {MODES.find((item) => item.id === mode)?.hint}
        </span>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="border-border bg-card rounded-xl border p-5 lg:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <Radar className="text-primary h-5 w-5" />
            <h2 className="font-display text-lg font-semibold">Command</h2>
            <Badge variant="secondary" className="ml-auto capitalize">
              {mode} mode
            </Badge>
          </div>
          <div className="border-border bg-muted/30 mb-3 max-h-[380px] space-y-3 overflow-y-auto rounded-lg border p-3">
            {turns.length === 0 && !sendCommand.isPending ? (
              <div className="text-muted-foreground py-8 text-center text-sm">
                <Bot className="mx-auto mb-2 h-8 w-8" />
                Ask your AI team anything — they work from live records, not samples.
                <p className="mt-1 text-xs">
                  Ask and Analyze are read-only. Create drafts records. Execute escalates sensitive
                  finance actions. Automate saves an editable draft workflow.
                </p>
              </div>
            ) : null}
            {sendCommand.isPending ? (
              <div className="text-muted-foreground flex items-center gap-2 text-sm">
                <Loader2 className="h-4 w-4 animate-spin" /> Routing to an AI employee…
              </div>
            ) : null}
            {turns.map((turn) => (
              <div key={turn.id} className="space-y-2">
                <div className="flex justify-end">
                  <div className="bg-primary text-primary-foreground max-w-[85%] rounded-lg px-3 py-2 text-sm">
                    {turn.prompt}
                    <span className="mt-1 block text-[10px] uppercase opacity-70">
                      {turn.mode} mode
                    </span>
                  </div>
                </div>
                <div className="flex items-start gap-2">
                  <span className="bg-primary/10 text-primary flex h-7 w-7 shrink-0 items-center justify-center rounded-full">
                    <Bot className="h-4 w-4" />
                  </span>
                  <div className="border-border bg-background max-w-[90%] rounded-lg border px-3 py-2 text-sm">
                    <div className="mb-1 flex flex-wrap items-center gap-2">
                      <span className="text-muted-foreground text-xs">
                        {turn.result.agent?.name ?? "AI Operations"}
                        {turn.result.agent?.job_title ? ` · ${turn.result.agent.job_title}` : ""}
                      </span>
                      <StatusPill status={turn.result.status} />
                      {turn.result.requires_approval ? (
                        <Badge variant="outline" className="gap-1 text-xs">
                          <ShieldCheck className="h-3 w-3" /> Approval required
                        </Badge>
                      ) : null}
                    </div>
                    <div className="space-y-2 [&_h1]:text-base [&_h1]:font-semibold [&_h2]:text-sm [&_h2]:font-semibold [&_h2]:uppercase [&_h3]:font-semibold [&_li]:ml-4 [&_ol]:list-decimal [&_ul]:list-disc">
                      <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSanitize]}>
                        {turn.result.answer || ""}
                      </ReactMarkdown>
                    </div>
                    {turn.result.error ? (
                      <p className="text-destructive mt-1 text-xs">{turn.result.error}</p>
                    ) : null}
                    {turn.result.metadata &&
                    typeof turn.result.metadata.record === "object" &&
                    turn.result.metadata.record !== null &&
                    "id" in (turn.result.metadata.record as Record<string, unknown>) &&
                    turn.mode === "automate" ? (
                      <Link
                        href={ROUTES.workflowBuilder(
                          String((turn.result.metadata.record as Record<string, unknown>).id),
                        )}
                        className="text-primary mt-2 inline-flex text-xs font-medium hover:underline"
                      >
                        Open draft in workflow builder →
                      </Link>
                    ) : null}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS[mode].map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => submit(suggestion)}
                className="border-border text-muted-foreground hover:text-foreground rounded-full border px-3 py-1 text-xs"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <div className="mt-3 flex items-end gap-2">
            <Textarea
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  submit();
                }
              }}
              placeholder={
                mode === "automate"
                  ? "Describe the workflow you want drafted…"
                  : "e.g. Prepare a budget of 10000 for operations"
              }
              className="min-h-[52px] resize-none"
            />
            <VoiceInputButton
              disabled={sendCommand.isPending}
              onTranscript={(text) => setPrompt((prev) => (prev ? `${prev} ${text}` : text))}
            />
            <Button onClick={() => submit()} disabled={!prompt.trim() || sendCommand.isPending}>
              {sendCommand.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>

        <div className="space-y-4">
          <div className="border-border bg-card rounded-xl border p-5">
            <h2 className="font-display mb-3 text-sm font-semibold">Awaiting approval</h2>
            {tasks.isLoading ? (
              <Skeleton className="h-16 w-full" />
            ) : awaiting.length === 0 ? (
              <p className="text-muted-foreground text-sm">Nothing waiting on you.</p>
            ) : (
              <div className="space-y-2">
                {awaiting.map((task) => {
                  const isConfirming = confirming?.taskId === task.id;
                  return (
                    <div key={task.id} className="border-border rounded-lg border p-2 text-sm">
                      <p className="font-medium">{task.title}</p>
                      <p className="text-muted-foreground text-xs">{task.agent?.name ?? "AI"}</p>
                      {isConfirming ? (
                        <div className="border-primary/30 bg-primary/5 mt-2 rounded-md border p-2">
                          <p className="mb-2 text-xs">
                            Confirm you want to <strong>{confirming.decision}</strong> this action.
                            This is recorded in the audit trail.
                          </p>
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              onClick={confirmDecision}
                              disabled={decideTask.isPending}
                            >
                              {decideTask.isPending ? (
                                <Loader2 className="h-3 w-3 animate-spin" />
                              ) : null}
                              Confirm {confirming.decision}
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => setConfirming(null)}>
                              Cancel
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div className="mt-2 flex gap-2">
                          <Button
                            size="sm"
                            onClick={() => setConfirming({ taskId: task.id, decision: "approve" })}
                            disabled={decideTask.isPending}
                          >
                            Approve
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => setConfirming({ taskId: task.id, decision: "reject" })}
                            disabled={decideTask.isPending}
                          >
                            Reject
                          </Button>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="border-border bg-card rounded-xl border p-5">
            <h2 className="font-display mb-3 text-sm font-semibold">Active tasks</h2>
            {tasks.isLoading ? (
              <Skeleton className="h-16 w-full" />
            ) : active.length === 0 ? (
              <p className="text-muted-foreground text-sm">No active tasks.</p>
            ) : (
              <div className="space-y-2">
                {active.slice(0, 6).map((task) => (
                  <div key={task.id} className="border-border rounded-lg border p-2 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-medium">{task.title}</p>
                      <StatusPill status={task.status} />
                    </div>
                    <p className="text-muted-foreground text-xs">
                      {task.agent?.name ?? "Unassigned"} · {humanize(task.priority)}
                    </p>
                    <Button
                      size="sm"
                      variant="outline"
                      className="mt-2"
                      onClick={() => executeTask.mutate(task.id)}
                      disabled={executeTask.isPending}
                    >
                      <Play className="mr-1 h-3 w-3" /> Run
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="border-border bg-card rounded-xl border p-5">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Clock className="text-primary h-4 w-4" />
            <h2 className="font-display text-sm font-semibold">AI activity timeline</h2>
          </div>
          <span className="text-muted-foreground text-xs">Live from your organization</span>
        </div>
        {activity.isLoading ? (
          <Skeleton className="h-24 w-full" />
        ) : (activity.data ?? []).length === 0 ? (
          <p className="text-muted-foreground text-sm">
            No AI activity yet. Send an instruction above to start the audit trail.
          </p>
        ) : (
          <div className="space-y-2">
            {(activity.data ?? []).map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => reopenActivity(item)}
                title="Reopen this conversation and continue"
                className="border-border hover:bg-muted/50 flex w-full cursor-pointer flex-col gap-1 rounded-lg border p-3 text-left text-sm transition-colors sm:flex-row sm:items-start sm:gap-3"
              >
                <div className="bg-primary/10 text-primary flex h-7 w-7 shrink-0 items-center justify-center rounded-full">
                  {item.status === "completed" ? (
                    <CheckCircle2 className="h-4 w-4" />
                  ) : item.status === "rejected" || item.status === "failed" ? (
                    <XCircle className="h-4 w-4" />
                  ) : (
                    <Clock className="h-4 w-4" />
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold uppercase">{item.mode}</span>
                    <StatusPill status={item.status} />
                    {item.tool ? (
                      <Badge variant="outline" className="text-[10px]">
                        {humanize(item.tool)}
                      </Badge>
                    ) : null}
                    <span className="text-muted-foreground ml-auto text-xs">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="mt-1 font-medium">{item.instruction}</p>
                  {item.summary ? (
                    <p className="text-muted-foreground line-clamp-2 text-xs">{item.summary}</p>
                  ) : null}
                  {item.agent ? (
                    <p className="text-muted-foreground mt-1 text-xs">
                      {item.agent.name} · {item.agent.job_title}
                    </p>
                  ) : null}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
