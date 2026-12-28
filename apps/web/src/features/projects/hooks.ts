"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createProject,
  createTask,
  deleteProject,
  deleteTask,
  fetchProjects,
  fetchProjectsSummary,
  fetchTasks,
  updateProject,
  updateTask,
} from "@/features/projects/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const projectKeys = {
  all: ["projects"] as const,
  summary: (orgId: string) => ["projects", "summary", orgId] as const,
  list: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["projects", "list", orgId, filters ?? {}] as const,
  tasks: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["projects", "tasks", orgId, filters ?? {}] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateProjects() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: projectKeys.all });
  };
}

export function useProjectsSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: projectKeys.summary(orgId),
    queryFn: () => fetchProjectsSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useProjects(filters?: { status?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: projectKeys.list(orgId, filters),
    queryFn: () => fetchProjects(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useProjectTasks(filters?: { projectId?: string; status?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: projectKeys.tasks(orgId, filters),
    queryFn: () => fetchTasks(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useCreateProject() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createProject(orgId, payload),
    onSuccess: () => {
      toast.success("Project created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateProject() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (input: { id: string; payload: Record<string, unknown> }) =>
      updateProject(orgId, input.id, input.payload),
    onSuccess: () => {
      toast.success("Project updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDeleteProject() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (id: string) => deleteProject(orgId, id),
    onSuccess: () => {
      toast.success("Project deleted");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateProjectTask() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createTask(orgId, payload),
    onSuccess: () => {
      toast.success("Task created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateProjectTask() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (input: { id: string; payload: Record<string, unknown> }) =>
      updateTask(orgId, input.id, input.payload),
    onSuccess: () => {
      toast.success("Task updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDeleteProjectTask() {
  const orgId = useOrgId();
  const invalidate = useInvalidateProjects();
  return useMutation({
    mutationFn: (id: string) => deleteTask(orgId, id),
    onSuccess: () => {
      toast.success("Task deleted");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
