"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createEmployee,
  createGoal,
  createTask,
  decideTask,
  executeTask,
  fetchActivity,
  fetchEmployeeCatalog,
  fetchEmployees,
  fetchGoals,
  fetchPerformance,
  fetchTasks,
  seedEmployees,
  sendCommand,
  updateEmployee,
  updateGoal,
} from "@/features/agents/api/agents-workspace-api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import type { CommandMode } from "@/features/agents/types/workspace";
import { getErrorMessage } from "@/lib/api/errors";

export const workspaceKeys = {
  all: ["agent-workspace"] as const,
  catalog: ["agent-workspace", "catalog"] as const,
  employees: (orgId: string, department?: string) =>
    ["agent-workspace", "employees", orgId, department ?? ""] as const,
  tasks: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["agent-workspace", "tasks", orgId, filters ?? {}] as const,
  goals: (orgId: string) => ["agent-workspace", "goals", orgId] as const,
  performance: (orgId: string) => ["agent-workspace", "performance", orgId] as const,
  activity: (orgId: string, filters?: Record<string, string | number | undefined>) =>
    ["agent-workspace", "activity", orgId, filters ?? {}] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

export function useEmployeeCatalog() {
  return useQuery({
    queryKey: workspaceKeys.catalog,
    queryFn: fetchEmployeeCatalog,
    staleTime: 60 * 60 * 1000,
  });
}

export function useEmployees(department?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: workspaceKeys.employees(orgId, department),
    queryFn: () => fetchEmployees(orgId, { department }),
    enabled: Boolean(orgId),
  });
}

export function useTasks(filters?: { status?: string; department?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: workspaceKeys.tasks(orgId, filters),
    queryFn: () => fetchTasks(orgId, filters),
    enabled: Boolean(orgId),
    refetchInterval: 12_000,
  });
}

export function useGoals() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: workspaceKeys.goals(orgId),
    queryFn: () => fetchGoals(orgId),
    enabled: Boolean(orgId),
  });
}

export function usePerformance() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: workspaceKeys.performance(orgId),
    queryFn: () => fetchPerformance(orgId),
    enabled: Boolean(orgId),
  });
}

function useWorkspaceInvalidate() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: workspaceKeys.all });
  };
}

export function useSeedEmployees() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: () => seedEmployees(orgId),
    onSuccess: (items) => {
      toast.success(`${items.length} AI employees onboarded`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateEmployee() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createEmployee(orgId, payload),
    onSuccess: () => {
      toast.success("AI employee created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateEmployee() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (input: { id: string; payload: Record<string, unknown> }) =>
      updateEmployee(orgId, input.id, input.payload),
    onSuccess: () => {
      toast.success("Employee updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateTask() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createTask(orgId, payload),
    onSuccess: () => {
      toast.success("Task created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useExecuteTask() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (taskId: string) => executeTask(orgId, taskId),
    onSuccess: (task) => {
      toast.success(`Task ${task.status.replace(/_/g, " ")}`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDecideTask() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (input: { taskId: string; decision: "approve" | "reject" }) =>
      decideTask(orgId, input.taskId, input.decision),
    onSuccess: () => {
      toast.success("Task updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useSendCommand() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (input: {
      message: string;
      agentId?: string;
      department?: string;
      mode?: CommandMode;
    }) => sendCommand(orgId, input.message, input),
    onError: (error) => toast.error(getErrorMessage(error)),
    onSettled: () => invalidate(),
  });
}

export function useActivity(filters?: { mode?: string; status?: string; limit?: number }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: workspaceKeys.activity(orgId, filters),
    queryFn: () => fetchActivity(orgId, filters),
    enabled: Boolean(orgId),
    refetchInterval: 15_000,
  });
}

export function useCreateGoal() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createGoal(orgId, payload),
    onSuccess: () => {
      toast.success("Goal created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateGoal() {
  const orgId = useOrgId();
  const invalidate = useWorkspaceInvalidate();
  return useMutation({
    mutationFn: (input: { id: string; payload: Record<string, unknown> }) =>
      updateGoal(orgId, input.id, input.payload),
    onSuccess: () => {
      toast.success("Goal updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
