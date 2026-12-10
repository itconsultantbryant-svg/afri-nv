"use client";

import { useMemo, useState } from "react";
import { Bot, CheckCircle2, ListChecks, Sparkles, TrendingUp } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useEmployees,
  usePerformance,
  useSeedEmployees,
} from "@/features/agents/hooks/use-agent-workspace";
import type { AIEmployee } from "@/features/agents/types/workspace";
import { StatusPill, humanize } from "@/features/finance/components/finance-ui";
import { cn } from "@/lib/utils/cn";

const DEPT_FILTERS = [
  "All",
  "Finance",
  "Operations",
  "Sales",
  "Marketing",
  "Human Resources",
  "Customer Support",
  "Projects",
  "Administration",
  "Executive",
];

function EmployeeDialog({
  employee,
  open,
  onOpenChange,
}: {
  employee: AIEmployee | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  if (!employee) return null;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Bot className="h-5 w-5" /> {employee.name}
          </DialogTitle>
          <DialogDescription>
            {employee.job_title} · {employee.department} · {humanize(employee.type)}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <StatusPill status={employee.status} />
            <Badge variant="outline">{employee.open_tasks} open</Badge>
            <Badge variant="outline">{employee.completed_tasks} completed</Badge>
          </div>
          {employee.description ? (
            <p className="text-muted-foreground text-sm">{employee.description}</p>
          ) : null}
          {employee.responsibilities.length ? (
            <section>
              <h4 className="mb-1 text-sm font-semibold">Responsibilities</h4>
              <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
                {employee.responsibilities.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          ) : null}
          {employee.objectives.length ? (
            <section>
              <h4 className="mb-1 text-sm font-semibold">Objectives</h4>
              <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
                {employee.objectives.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          ) : null}
          {employee.kpis.length ? (
            <section>
              <h4 className="mb-1 text-sm font-semibold">KPIs</h4>
              <div className="flex flex-wrap gap-2">
                {employee.kpis.map((kpi) => (
                  <Badge key={kpi} variant="secondary">
                    {kpi}
                  </Badge>
                ))}
              </div>
            </section>
          ) : null}
          <section className="border-border grid gap-3 rounded-lg border p-3 text-sm sm:grid-cols-2">
            <div>
              <p className="text-muted-foreground text-xs">Approval authority</p>
              <p>{employee.approval_authority || "None"}</p>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Reports</p>
              <p>{employee.reporting_frequency || "—"}</p>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Schedule</p>
              <p>{employee.work_schedule || "—"}</p>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Permissions</p>
              <p>{employee.permissions.length ? employee.permissions.join(", ") : "—"}</p>
            </div>
          </section>
        </div>
      </DialogContent>
    </Dialog>
  );
}

export function AIEmployeesWorkspace() {
  const [department, setDepartment] = useState("All");
  const [selected, setSelected] = useState<AIEmployee | null>(null);
  const { data, isLoading, isError, error } = useEmployees(
    department === "All" ? undefined : department,
  );
  const performance = usePerformance();
  const seed = useSeedEmployees();

  const totals = performance.data?.totals;
  const employees = useMemo(() => data ?? [], [data]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Employees"
        description="Your AI workforce — each employee has a role, responsibilities, KPIs, and approval limits."
        actions={
          <Button onClick={() => seed.mutate()} disabled={seed.isPending}>
            <Sparkles className="mr-2 h-4 w-4" />
            {seed.isPending ? "Onboarding…" : "Onboard team"}
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="border-border bg-card rounded-xl border p-5">
          <div className="flex items-center justify-between">
            <p className="text-muted-foreground text-sm">Employees</p>
            <Bot className="text-muted-foreground/70 h-4 w-4" />
          </div>
          <p className="font-display mt-2 text-2xl font-semibold">{totals?.employees ?? 0}</p>
          <p className="text-muted-foreground mt-1 text-xs">
            {totals?.active_employees ?? 0} active
          </p>
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <div className="flex items-center justify-between">
            <p className="text-muted-foreground text-sm">Tasks completed</p>
            <CheckCircle2 className="text-muted-foreground/70 h-4 w-4" />
          </div>
          <p className="font-display mt-2 text-2xl font-semibold">{totals?.completed ?? 0}</p>
          <p className="text-muted-foreground mt-1 text-xs">{totals?.pending ?? 0} pending</p>
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <div className="flex items-center justify-between">
            <p className="text-muted-foreground text-sm">Completion rate</p>
            <TrendingUp className="text-muted-foreground/70 h-4 w-4" />
          </div>
          <p className="font-display mt-2 text-2xl font-semibold">
            {totals?.completion_rate ?? 0}%
          </p>
        </div>
        <div className="border-border bg-card rounded-xl border p-5">
          <div className="flex items-center justify-between">
            <p className="text-muted-foreground text-sm">Awaiting approval</p>
            <ListChecks className="text-muted-foreground/70 h-4 w-4" />
          </div>
          <p className="font-display mt-2 text-2xl font-semibold">
            {totals?.awaiting_approval ?? 0}
          </p>
          <p className="text-muted-foreground mt-1 text-xs">{totals?.overdue ?? 0} overdue</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {DEPT_FILTERS.map((item) => (
          <button
            key={item}
            type="button"
            onClick={() => setDepartment(item)}
            className={cn(
              "rounded-full border px-3 py-1 text-sm transition-colors",
              department === item
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border text-muted-foreground hover:text-foreground",
            )}
          >
            {item}
          </button>
        ))}
      </div>

      {isError ? (
        <div className="border-destructive/40 bg-destructive/5 text-destructive rounded-lg border p-4 text-sm">
          {error instanceof Error ? error.message : "Unable to load AI employees."}
        </div>
      ) : isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-40 w-full" />
          ))}
        </div>
      ) : employees.length === 0 ? (
        <div className="border-border flex flex-col items-center gap-3 rounded-xl border border-dashed p-10 text-center">
          <Bot className="text-muted-foreground h-8 w-8" />
          <p className="font-medium">No AI employees yet</p>
          <p className="text-muted-foreground text-sm">
            Onboard the default AI team to give your business an operating workforce.
          </p>
          <Button onClick={() => seed.mutate()} disabled={seed.isPending}>
            <Sparkles className="mr-2 h-4 w-4" /> Onboard team
          </Button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {employees.map((employee) => (
            <button
              key={employee.id}
              type="button"
              onClick={() => setSelected(employee)}
              className="border-border bg-card hover:border-primary/50 rounded-xl border p-5 text-left transition-colors"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span
                    className="flex h-10 w-10 items-center justify-center rounded-full text-white"
                    style={{ backgroundColor: employee.avatar_color || "#7c3aed" }}
                  >
                    <Bot className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="font-medium">{employee.name}</p>
                    <p className="text-muted-foreground text-xs">{employee.job_title}</p>
                  </div>
                </div>
                <StatusPill status={employee.status} />
              </div>
              <p className="text-muted-foreground mt-3 line-clamp-2 text-sm">
                {employee.description || employee.department}
              </p>
              <div className="text-muted-foreground mt-3 flex items-center gap-3 text-xs">
                <span>{employee.department}</span>
                <span>·</span>
                <span>{employee.open_tasks} open</span>
                <span>·</span>
                <span>{employee.completed_tasks} done</span>
              </div>
            </button>
          ))}
        </div>
      )}

      <EmployeeDialog
        employee={selected}
        open={Boolean(selected)}
        onOpenChange={(next) => {
          if (!next) setSelected(null);
        }}
      />
    </div>
  );
}
