"use client";

import { useMemo, useState, type FormEvent } from "react";
import { AlertTriangle, CheckCircle2, FolderKanban, ListTodo, Plus, Trash2, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  EmptyState,
  ErrorState,
  KpiCard,
  StatusPill,
  formatMoney,
  humanize,
} from "@/features/finance/components/finance-ui";
import {
  useCreateProject,
  useCreateProjectTask,
  useDeleteProject,
  useDeleteProjectTask,
  useProjectTasks,
  useProjects,
  useProjectsSummary,
  useUpdateProject,
  useUpdateProjectTask,
} from "@/features/projects/hooks";
import type { ProjectTask } from "@/features/projects/types";
import { cn } from "@/lib/utils/cn";

const PROJECT_STATUSES = ["planning", "active", "on_hold", "completed", "cancelled"];
const PRIORITIES = ["low", "medium", "high", "critical"];
const TASK_STATUSES = ["todo", "in_progress", "review", "blocked", "done"];
const TASK_PRIORITIES = ["low", "medium", "high", "urgent"];

const emptyProject = {
  name: "",
  description: "",
  status: "planning",
  priority: "medium",
  due_date: "",
  budget_amount: "",
};

const emptyTask = {
  project_id: "",
  title: "",
  description: "",
  status: "todo",
  priority: "medium",
  assignee_name: "",
  due_date: "",
  estimated_hours: "",
};

export function ProjectsWorkspace() {
  const [showProjectForm, setShowProjectForm] = useState(false);
  const [showTaskForm, setShowTaskForm] = useState(false);
  const [projectForm, setProjectForm] = useState(emptyProject);
  const [taskForm, setTaskForm] = useState(emptyTask);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState("");

  const summary = useProjectsSummary();
  const projects = useProjects(statusFilter ? { status: statusFilter } : undefined);
  const tasks = useProjectTasks(selectedProjectId ? { projectId: selectedProjectId } : undefined);
  const createProject = useCreateProject();
  const updateProject = useUpdateProject();
  const deleteProject = useDeleteProject();
  const createTask = useCreateProjectTask();
  const updateTask = useUpdateProjectTask();
  const deleteTask = useDeleteProjectTask();

  const grouped = useMemo(() => {
    const map: Record<string, ProjectTask[]> = {
      todo: [],
      in_progress: [],
      review: [],
      blocked: [],
      done: [],
    };
    for (const task of tasks.data ?? []) {
      (map[task.status] ??= []).push(task);
    }
    return map;
  }, [tasks.data]);

  function submitProject(event: FormEvent) {
    event.preventDefault();
    createProject.mutate(
      {
        ...projectForm,
        due_date: projectForm.due_date || null,
        budget_amount: projectForm.budget_amount || "0.00",
      },
      {
        onSuccess: () => {
          setProjectForm(emptyProject);
          setShowProjectForm(false);
        },
      },
    );
  }

  function submitTask(event: FormEvent) {
    event.preventDefault();
    createTask.mutate(
      {
        ...taskForm,
        due_date: taskForm.due_date || null,
        estimated_hours: taskForm.estimated_hours || "0.00",
      },
      {
        onSuccess: () => {
          setTaskForm({ ...emptyTask, project_id: taskForm.project_id });
          setShowTaskForm(false);
        },
      },
    );
  }

  if (summary.isError) {
    return (
      <div>
        <PageHeader title="Projects & Tasks" description="Deliver work with visibility." />
        <ErrorState message="Could not load projects. Check your organization permissions." />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Projects & Tasks"
        description="Plan projects, track tasks across a live board, and keep budgets and deadlines in view."
        actions={
          <div className="flex gap-2">
            <Button variant="outline" onClick={() => setShowTaskForm((value) => !value)}>
              <ListTodo className="mr-1.5 h-4 w-4" /> New task
            </Button>
            <Button onClick={() => setShowProjectForm((value) => !value)}>
              <Plus className="mr-1.5 h-4 w-4" /> New project
            </Button>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-28" />)
        ) : (
          <>
            <KpiCard
              label="Projects"
              value={summary.data?.projects ?? 0}
              hint={`${summary.data?.active_projects ?? 0} active`}
              icon={FolderKanban}
            />
            <KpiCard
              label="Open tasks"
              value={summary.data?.open_tasks ?? 0}
              hint={`${summary.data?.tasks ?? 0} total`}
              icon={ListTodo}
            />
            <KpiCard
              label="Completed"
              value={summary.data?.completed_tasks ?? 0}
              tone="positive"
              icon={CheckCircle2}
            />
            <KpiCard
              label="Overdue"
              value={summary.data?.overdue_tasks ?? 0}
              tone={(summary.data?.overdue_tasks ?? 0) > 0 ? "negative" : "default"}
              icon={AlertTriangle}
            />
          </>
        )}
      </div>

      {showProjectForm ? (
        <form
          onSubmit={submitProject}
          className="border-border bg-card space-y-4 rounded-xl border p-5"
        >
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold">New project</h2>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setShowProjectForm(false)}
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <div className="space-y-1.5 md:col-span-2">
              <Label>Project name *</Label>
              <Input
                required
                value={projectForm.name}
                onChange={(e) => setProjectForm({ ...projectForm, name: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Status</Label>
              <Select
                value={projectForm.status}
                onChange={(e) => setProjectForm({ ...projectForm, status: e.target.value })}
              >
                {PROJECT_STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Priority</Label>
              <Select
                value={projectForm.priority}
                onChange={(e) => setProjectForm({ ...projectForm, priority: e.target.value })}
              >
                {PRIORITIES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Due date</Label>
              <Input
                type="date"
                value={projectForm.due_date}
                onChange={(e) => setProjectForm({ ...projectForm, due_date: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Budget (USD)</Label>
              <Input
                type="number"
                min="0"
                step="0.01"
                value={projectForm.budget_amount}
                onChange={(e) => setProjectForm({ ...projectForm, budget_amount: e.target.value })}
              />
            </div>
            <div className="space-y-1.5 md:col-span-3">
              <Label>Description</Label>
              <Textarea
                className="min-h-[60px]"
                value={projectForm.description}
                onChange={(e) => setProjectForm({ ...projectForm, description: e.target.value })}
              />
            </div>
          </div>
          <Button type="submit" disabled={createProject.isPending}>
            {createProject.isPending ? "Saving…" : "Create project"}
          </Button>
        </form>
      ) : null}

      {showTaskForm ? (
        <form
          onSubmit={submitTask}
          className="border-border bg-card space-y-4 rounded-xl border p-5"
        >
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold">New task</h2>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setShowTaskForm(false)}
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="grid gap-4 md:grid-cols-4">
            <div className="space-y-1.5">
              <Label>Project *</Label>
              <Select
                required
                value={taskForm.project_id}
                onChange={(e) => setTaskForm({ ...taskForm, project_id: e.target.value })}
              >
                <option value="">Select project</option>
                {(projects.data ?? []).map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5 md:col-span-3">
              <Label>Task title *</Label>
              <Input
                required
                value={taskForm.title}
                onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Status</Label>
              <Select
                value={taskForm.status}
                onChange={(e) => setTaskForm({ ...taskForm, status: e.target.value })}
              >
                {TASK_STATUSES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Priority</Label>
              <Select
                value={taskForm.priority}
                onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}
              >
                {TASK_PRIORITIES.map((item) => (
                  <option key={item} value={item}>
                    {humanize(item)}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Assignee</Label>
              <Input
                placeholder="Name or team"
                value={taskForm.assignee_name}
                onChange={(e) => setTaskForm({ ...taskForm, assignee_name: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Due date</Label>
              <Input
                type="date"
                value={taskForm.due_date}
                onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Estimated hours</Label>
              <Input
                type="number"
                min="0"
                step="0.25"
                value={taskForm.estimated_hours}
                onChange={(e) => setTaskForm({ ...taskForm, estimated_hours: e.target.value })}
              />
            </div>
            <div className="space-y-1.5 md:col-span-3">
              <Label>Description</Label>
              <Input
                value={taskForm.description}
                onChange={(e) => setTaskForm({ ...taskForm, description: e.target.value })}
              />
            </div>
          </div>
          <Button type="submit" disabled={createTask.isPending}>
            {createTask.isPending ? "Saving…" : "Create task"}
          </Button>
        </form>
      ) : null}

      <div className="border-border bg-card overflow-hidden rounded-xl border">
        <div className="border-border flex flex-wrap items-center justify-between gap-2 border-b p-4">
          <h2 className="font-display font-semibold">Projects</h2>
          <Select
            className="w-44"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            {PROJECT_STATUSES.map((item) => (
              <option key={item} value={item}>
                {humanize(item)}
              </option>
            ))}
          </Select>
        </div>
        {projects.isLoading ? (
          <div className="p-4">
            <Skeleton className="h-32 w-full" />
          </div>
        ) : (projects.data ?? []).length === 0 ? (
          <div className="p-4">
            <EmptyState
              title="No projects yet"
              description="Create a project to start tracking tasks, budgets, and deadlines."
            />
          </div>
        ) : (
          <div className="grid gap-3 p-4 md:grid-cols-2 xl:grid-cols-3">
            {(projects.data ?? []).map((project) => (
              <div
                key={project.id}
                className={cn(
                  "border-border hover:border-primary/40 cursor-pointer rounded-xl border p-4 transition-colors",
                  selectedProjectId === project.id && "border-primary ring-primary/20 ring-2",
                )}
                onClick={() => setSelectedProjectId(project.id)}
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="font-medium">{project.name}</p>
                  <StatusPill status={project.status} />
                </div>
                <p className="text-muted-foreground mt-1 line-clamp-2 text-xs">
                  {project.description || "No description"}
                </p>
                <div className="bg-muted mt-3 h-1.5 overflow-hidden rounded-full">
                  <div
                    className="bg-primary h-full rounded-full transition-all"
                    style={{ width: `${project.progress}%` }}
                  />
                </div>
                <div className="text-muted-foreground mt-2 flex items-center justify-between text-xs">
                  <span>
                    {project.completed_tasks}/{project.task_count} tasks · {project.progress}%
                  </span>
                  <span>{project.due_date ?? "No due date"}</span>
                </div>
                <div className="mt-3 flex items-center justify-between gap-2">
                  <span className="text-muted-foreground text-xs">
                    {formatMoney(project.budget_amount, project.currency)} budget ·{" "}
                    {humanize(project.priority)}
                  </span>
                  <div className="flex items-center gap-1">
                    <Select
                      className="h-8 w-28 text-xs"
                      value={project.status}
                      onClick={(e) => e.stopPropagation()}
                      onChange={(e) =>
                        updateProject.mutate({
                          id: project.id,
                          payload: { status: e.target.value },
                        })
                      }
                    >
                      {PROJECT_STATUSES.map((item) => (
                        <option key={item} value={item}>
                          {humanize(item)}
                        </option>
                      ))}
                    </Select>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8"
                      aria-label={`Delete ${project.name}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteProject.mutate(project.id);
                      }}
                      disabled={deleteProject.isPending}
                    >
                      <Trash2 className="text-muted-foreground h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="border-border bg-card rounded-xl border p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-display font-semibold">Task board</h2>
            <p className="text-muted-foreground text-xs">
              {selectedProjectId
                ? "Showing tasks for the selected project"
                : "Showing all project tasks"}
            </p>
          </div>
          {selectedProjectId ? (
            <Button variant="outline" size="sm" onClick={() => setSelectedProjectId("")}>
              Show all projects
            </Button>
          ) : null}
        </div>
        {tasks.isLoading ? (
          <Skeleton className="h-40 w-full" />
        ) : (tasks.data ?? []).length === 0 ? (
          <EmptyState title="No tasks" description="Create a task to populate the live board." />
        ) : (
          <div className="grid gap-3 lg:grid-cols-5">
            {TASK_STATUSES.map((status) => (
              <div key={status} className="bg-muted/30 rounded-lg p-2">
                <div className="mb-2 flex items-center justify-between px-1">
                  <span className="text-xs font-semibold uppercase">{humanize(status)}</span>
                  <span className="text-muted-foreground text-xs">
                    {(grouped[status] ?? []).length}
                  </span>
                </div>
                <div className="space-y-2">
                  {(grouped[status] ?? []).map((task) => (
                    <div
                      key={task.id}
                      className="border-border bg-background rounded-lg border p-2.5 text-sm"
                    >
                      <div className="flex items-start justify-between gap-1">
                        <p className="font-medium">{task.title}</p>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-6 w-6 shrink-0"
                          aria-label={`Delete ${task.title}`}
                          onClick={() => deleteTask.mutate(task.id)}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                      <p className="text-muted-foreground mt-1 text-xs">{task.project_name}</p>
                      <div className="text-muted-foreground mt-1 flex flex-wrap gap-x-2 text-[11px]">
                        <span>{humanize(task.priority)}</span>
                        {task.assignee_name ? <span>· {task.assignee_name}</span> : null}
                        {task.due_date ? <span>· {task.due_date}</span> : null}
                      </div>
                      <Select
                        className="mt-2 h-8 text-xs"
                        value={task.status}
                        onChange={(e) =>
                          updateTask.mutate({
                            id: task.id,
                            payload: { status: e.target.value },
                          })
                        }
                      >
                        {TASK_STATUSES.map((item) => (
                          <option key={item} value={item}>
                            {humanize(item)}
                          </option>
                        ))}
                      </Select>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
