"use client";

import { useState } from "react";
import { Bot, Loader2, Play, Radar, Send, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useDecideTask,
  useExecuteTask,
  useSendCommand,
  useTasks,
} from "@/features/agents/hooks/use-agent-workspace";
import type { CommandResult } from "@/features/agents/types/workspace";
import { StatusPill, humanize } from "@/features/finance/components/finance-ui";

const SUGGESTIONS = [
  "Review this month's finances",
  "Show overdue invoices",
  "Prepare a budget of 10000 for operations",
  "Record a 500 rent expense",
  "Summarize open tasks by department",
];

type Turn = { id: string; prompt: string; result: CommandResult };

export function CommandCenter() {
  const [prompt, setPrompt] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const sendCommand = useSendCommand();
  const tasks = useTasks();
  const executeTask = useExecuteTask();
  const decideTask = useDecideTask();

  function submit(message?: string) {
    const text = (message ?? prompt).trim();
    if (!text) return;
    const id = `${Date.now()}`;
    setPrompt("");
    sendCommand.mutate(
      { message: text },
      {
        onSuccess: (result) => {
          setTurns((prev) => [{ id, prompt: text, result }, ...prev]);
        },
      },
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
        description="Give instructions in plain language. The right AI employee routes the work, uses real records, and escalates sensitive actions for approval."
      />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="border-border bg-card rounded-xl border p-5 lg:col-span-2">
          <div className="mb-3 flex items-center gap-2">
            <Radar className="text-primary h-5 w-5" />
            <h2 className="font-display text-lg font-semibold">Command</h2>
          </div>
          <div className="border-border bg-muted/30 mb-3 max-h-[360px] space-y-3 overflow-y-auto rounded-lg border p-3">
            {turns.length === 0 && !sendCommand.isPending ? (
              <div className="text-muted-foreground py-8 text-center text-sm">
                <Bot className="mx-auto mb-2 h-8 w-8" />
                Ask your AI team anything — they work from live records, not samples.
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
                    <p className="whitespace-pre-wrap">{turn.result.answer}</p>
                    {turn.result.error ? (
                      <p className="text-destructive mt-1 text-xs">{turn.result.error}</p>
                    ) : null}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS.map((suggestion) => (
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
              placeholder="e.g. Prepare a budget of 10000 for operations"
              className="min-h-[52px] resize-none"
            />
            <Button onClick={() => submit()} disabled={!prompt.trim() || sendCommand.isPending}>
              <Send className="h-4 w-4" />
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
                {awaiting.map((task) => (
                  <div key={task.id} className="border-border rounded-lg border p-2 text-sm">
                    <p className="font-medium">{task.title}</p>
                    <p className="text-muted-foreground text-xs">{task.agent?.name ?? "AI"}</p>
                    <div className="mt-2 flex gap-2">
                      <Button
                        size="sm"
                        onClick={() => decideTask.mutate({ taskId: task.id, decision: "approve" })}
                        disabled={decideTask.isPending}
                      >
                        Approve
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => decideTask.mutate({ taskId: task.id, decision: "reject" })}
                        disabled={decideTask.isPending}
                      >
                        Reject
                      </Button>
                    </div>
                  </div>
                ))}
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
    </div>
  );
}
