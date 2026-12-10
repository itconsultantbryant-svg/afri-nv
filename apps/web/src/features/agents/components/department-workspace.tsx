"use client";

import { Bot, Target } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { useEmployees, useGoals, useTasks } from "@/features/agents/hooks/use-agent-workspace";
import { DEPARTMENT_SLUGS } from "@/features/agents/types/workspace";
import { StatusPill, humanize } from "@/features/finance/components/finance-ui";

export function DepartmentWorkspace({ slug }: { slug: string }) {
  const department = DEPARTMENT_SLUGS[slug] ?? humanize(slug);
  const employees = useEmployees(department);
  const tasks = useTasks({ department });
  const goals = useGoals();

  const departmentGoals = (goals.data ?? []).filter((goal) => goal.department === department);

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${department} Workspace`}
        description={`AI employees, tasks, and goals for the ${department} team.`}
      />

      <section>
        <h2 className="font-display mb-3 flex items-center gap-2 text-lg font-semibold">
          <Bot className="h-5 w-5" /> Team
        </h2>
        {employees.isLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-32 w-full" />
            ))}
          </div>
        ) : (employees.data ?? []).length === 0 ? (
          <p className="text-muted-foreground text-sm">
            No AI employees assigned to {department} yet.
          </p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {employees.data!.map((employee) => (
              <div key={employee.id} className="border-border bg-card rounded-xl border p-5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <span
                      className="flex h-9 w-9 items-center justify-center rounded-full text-white"
                      style={{ backgroundColor: employee.avatar_color || "#7c3aed" }}
                    >
                      <Bot className="h-4 w-4" />
                    </span>
                    <div>
                      <p className="font-medium">{employee.name}</p>
                      <p className="text-muted-foreground text-xs">{employee.job_title}</p>
                    </div>
                  </div>
                  <StatusPill status={employee.status} />
                </div>
                <p className="text-muted-foreground mt-3 line-clamp-2 text-sm">
                  {employee.description}
                </p>
                <div className="text-muted-foreground mt-2 text-xs">
                  {employee.open_tasks} open · {employee.completed_tasks} done
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display mb-3 text-lg font-semibold">Tasks</h2>
          {tasks.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : (tasks.data ?? []).length === 0 ? (
            <p className="text-muted-foreground text-sm">No tasks for this department.</p>
          ) : (
            <div className="space-y-2">
              {tasks.data!.slice(0, 10).map((task) => (
                <div key={task.id} className="border-border rounded-lg border p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-medium">{task.title}</p>
                    <StatusPill status={task.status} />
                  </div>
                  <p className="text-muted-foreground text-xs">
                    {task.agent?.name ?? "Unassigned"} · {humanize(task.priority)}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-border bg-card rounded-xl border p-5">
          <h2 className="font-display mb-3 flex items-center gap-2 text-lg font-semibold">
            <Target className="h-5 w-5" /> Goals
          </h2>
          {goals.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : departmentGoals.length === 0 ? (
            <p className="text-muted-foreground text-sm">No goals for this department.</p>
          ) : (
            <div className="space-y-2">
              {departmentGoals.map((goal) => (
                <div key={goal.id} className="border-border rounded-lg border p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-medium">{goal.title}</p>
                    <StatusPill status={goal.status} />
                  </div>
                  <div className="mt-2 flex items-center gap-2">
                    <div className="bg-muted h-1.5 flex-1 overflow-hidden rounded-full">
                      <div
                        className="bg-primary h-full"
                        style={{ width: `${Math.min(Math.max(goal.progress, 0), 100)}%` }}
                      />
                    </div>
                    <Badge variant="outline" className="text-xs">
                      {goal.progress}%
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
