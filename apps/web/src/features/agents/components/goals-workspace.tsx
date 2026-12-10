"use client";

import { useState } from "react";
import { Plus, Target } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useCreateGoal,
  useEmployees,
  useGoals,
  useUpdateGoal,
} from "@/features/agents/hooks/use-agent-workspace";
import type { AgentGoal } from "@/features/agents/types/workspace";
import { DEPARTMENTS } from "@/features/agents/types/workspace";
import { StatusPill, humanize } from "@/features/finance/components/finance-ui";

const CATEGORIES = [
  "strategic",
  "financial",
  "sales",
  "operational",
  "marketing",
  "project",
  "people",
];

function NewGoalDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const createGoal = useCreateGoal();
  const employees = useEmployees();
  const [form, setForm] = useState({
    title: "",
    category: "strategic",
    department: "",
    kpi: "",
    baseline_value: "0",
    target_value: "",
    current_value: "0",
    unit: "",
    deadline: "",
    description: "",
  });

  function submit() {
    createGoal.mutate(
      {
        ...form,
        deadline: form.deadline || null,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          setForm((prev) => ({ ...prev, title: "", kpi: "", target_value: "", description: "" }));
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create goal</DialogTitle>
          <DialogDescription>
            Goals track a KPI against a baseline and target. Progress updates automatically.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label>Title</Label>
            <Input
              value={form.title}
              onChange={(event) => setForm((prev) => ({ ...prev, title: event.target.value }))}
              placeholder="Reach 100k revenue"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Category</Label>
              <Select
                value={form.category}
                onChange={(event) => setForm((prev) => ({ ...prev, category: event.target.value }))}
              >
                {CATEGORIES.map((category) => (
                  <option key={category} value={category}>
                    {humanize(category)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Department</Label>
              <Select
                value={form.department}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, department: event.target.value }))
                }
              >
                <option value="">None</option>
                {DEPARTMENTS.map((dept) => (
                  <option key={dept} value={dept}>
                    {dept}
                  </option>
                ))}
              </Select>
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Baseline</Label>
              <Input
                type="number"
                step="0.01"
                value={form.baseline_value}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, baseline_value: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Target</Label>
              <Input
                type="number"
                step="0.01"
                value={form.target_value}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, target_value: event.target.value }))
                }
              />
            </div>
            <div className="space-y-1.5">
              <Label>Unit</Label>
              <Input
                value={form.unit}
                onChange={(event) => setForm((prev) => ({ ...prev, unit: event.target.value }))}
                placeholder="USD"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>KPI</Label>
              <Input
                value={form.kpi}
                onChange={(event) => setForm((prev) => ({ ...prev, kpi: event.target.value }))}
                placeholder="Monthly recurring revenue"
              />
            </div>
            <div className="space-y-1.5">
              <Label>Deadline</Label>
              <Input
                type="date"
                value={form.deadline}
                onChange={(event) => setForm((prev) => ({ ...prev, deadline: event.target.value }))}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>Description</Label>
            <Textarea
              value={form.description}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, description: event.target.value }))
              }
            />
          </div>
          {employees.data?.length ? (
            <p className="text-muted-foreground text-xs">
              Goals can be owned by any of your {employees.data.length} AI employees after creation.
            </p>
          ) : null}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={submit} disabled={!form.title || createGoal.isPending}>
            {createGoal.isPending ? "Creating…" : "Create goal"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function GoalCard({
  goal,
  onProgress,
}: {
  goal: AgentGoal;
  onProgress: (goal: AgentGoal) => void;
}) {
  const target = Number(goal.target_value);
  const current = Number(goal.current_value);
  const unit = goal.unit || "";
  return (
    <div className="border-border bg-card rounded-xl border p-5">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-medium">{goal.title}</p>
          <p className="text-muted-foreground text-xs">
            {humanize(goal.category)}
            {goal.department ? ` · ${goal.department}` : ""}
            {goal.owner_agent_name ? ` · ${goal.owner_agent_name}` : ""}
          </p>
        </div>
        <StatusPill status={goal.status} />
      </div>
      {goal.kpi ? <p className="text-muted-foreground mt-2 text-sm">{goal.kpi}</p> : null}
      <div className="mt-3">
        <div className="bg-muted h-2 w-full overflow-hidden rounded-full">
          <div
            className="bg-primary h-full"
            style={{ width: `${Math.min(Math.max(goal.progress, 0), 100)}%` }}
          />
        </div>
        <div className="text-muted-foreground mt-1 flex items-center justify-between text-xs">
          <span>
            {current.toLocaleString()} / {target.toLocaleString()} {unit}
          </span>
          <span>{goal.progress}%</span>
        </div>
      </div>
      <div className="mt-3 flex items-center justify-between">
        {goal.deadline ? (
          <span className="text-muted-foreground text-xs">Due {goal.deadline}</span>
        ) : (
          <span />
        )}
        <Button size="sm" variant="outline" onClick={() => onProgress(goal)}>
          Update progress
        </Button>
      </div>
    </div>
  );
}

export function GoalsWorkspace() {
  const { data, isLoading, isError, error } = useGoals();
  const updateGoal = useUpdateGoal();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<{ goal: AgentGoal; value: string } | null>(null);

  const goals = data ?? [];
  const achieved = goals.filter((goal) => goal.status === "achieved").length;
  const onTrack = goals.filter((goal) => goal.status === "on_track").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Goals"
        description="Company and department objectives tracked against measurable KPIs."
        actions={
          <Button onClick={() => setOpen(true)}>
            <Plus className="mr-2 h-4 w-4" /> New goal
          </Button>
        }
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="border-border bg-card rounded-xl border p-5">
          <p className="text-muted-foreground text-sm">Goals</p>
          <p className="font-display mt-2 text-2xl font-semibold">{goals.length}</p>
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <p className="text-muted-foreground text-sm">On track</p>
          <p className="font-display mt-2 text-2xl font-semibold">{onTrack}</p>
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <p className="text-muted-foreground text-sm">Achieved</p>
          <p className="font-display mt-2 text-2xl font-semibold">{achieved}</p>
        </div>
      </div>

      {isError ? (
        <div className="border-destructive/40 bg-destructive/5 text-destructive rounded-lg border p-4 text-sm">
          {error instanceof Error ? error.message : "Unable to load goals."}
        </div>
      ) : isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-40 w-full" />
          ))}
        </div>
      ) : goals.length === 0 ? (
        <div className="border-border flex flex-col items-center gap-3 rounded-xl border border-dashed p-10 text-center">
          <Target className="text-muted-foreground h-8 w-8" />
          <p className="font-medium">No goals yet</p>
          <p className="text-muted-foreground text-sm">
            Set a measurable goal to align your AI team around outcomes.
          </p>
          <Button onClick={() => setOpen(true)}>
            <Plus className="mr-2 h-4 w-4" /> New goal
          </Button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {goals.map((goal) => (
            <GoalCard
              key={goal.id}
              goal={goal}
              onProgress={(item) => setEditing({ goal: item, value: item.current_value })}
            />
          ))}
        </div>
      )}

      <NewGoalDialog open={open} onOpenChange={setOpen} />

      <Dialog
        open={Boolean(editing)}
        onOpenChange={(next) => {
          if (!next) setEditing(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Update progress</DialogTitle>
            <DialogDescription>{editing?.goal.title}</DialogDescription>
          </DialogHeader>
          <div className="space-y-1.5">
            <Label>Current value</Label>
            <Input
              type="number"
              step="0.01"
              value={editing?.value ?? ""}
              onChange={(event) =>
                setEditing((prev) => (prev ? { ...prev, value: event.target.value } : prev))
              }
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditing(null)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                if (!editing) return;
                updateGoal.mutate(
                  { id: editing.goal.id, payload: { current_value: editing.value } },
                  { onSuccess: () => setEditing(null) },
                );
              }}
              disabled={updateGoal.isPending}
            >
              {updateGoal.isPending ? "Saving…" : "Save"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
