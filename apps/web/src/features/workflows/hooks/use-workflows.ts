"use client";

import { useQuery } from "@tanstack/react-query";
import { fetchWorkflows } from "@/features/workflows/api/workflows-api";
import { useActiveOrganizationId } from "@/features/organizations/hooks/use-organizations";
import type { PaginatedResponse, Workflow } from "@/types/api";
import { ApiError } from "@/lib/api/errors";

const EMPTY_WORKFLOWS: PaginatedResponse<Workflow> = {
  count: 0,
  next: null,
  previous: null,
  results: [],
};

export const workflowKeys = {
  all: ["workflows"] as const,
  lists: (orgId: string | null) => [...workflowKeys.all, "list", orgId] as const,
  detail: (id: string) => [...workflowKeys.all, "detail", id] as const,
};

export function useWorkflows() {
  const orgId = useActiveOrganizationId();
  return useQuery({
    queryKey: workflowKeys.lists(orgId),
    enabled: Boolean(orgId),
    refetchInterval: 10_000,
    queryFn: async () => {
      try {
        return await fetchWorkflows(orgId);
      } catch (error) {
        if (
          error instanceof TypeError ||
          (error instanceof ApiError && (error.status >= 500 || error.isNotFound))
        ) {
          return EMPTY_WORKFLOWS;
        }
        throw error;
      }
    },
  });
}

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  applyWorkflowTemplate,
  createWorkflow,
  fetchWorkflowTemplates,
} from "@/features/workflows/api/workflows-api";
import { getErrorMessage } from "@/lib/api/errors";

export function useWorkflowTemplates() {
  const orgId = useActiveOrganizationId();
  return useQuery({
    queryKey: [...workflowKeys.all, "templates", orgId] as const,
    enabled: Boolean(orgId),
    queryFn: async () => {
      try {
        return await fetchWorkflowTemplates(orgId);
      } catch {
        return [];
      }
    },
  });
}

export function useApplyWorkflowTemplate() {
  const orgId = useActiveOrganizationId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (templateId: string) => applyWorkflowTemplate(templateId, orgId),
    onSuccess: (workflow) => {
      toast.success(`“${workflow.name}” created as a draft`);
      void queryClient.invalidateQueries({ queryKey: workflowKeys.lists(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateWorkflowDraft() {
  const orgId = useActiveOrganizationId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      createWorkflow({
        name: "Untitled workflow",
        description: "",
        status: "draft",
        organizationId: orgId,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: workflowKeys.lists(orgId) });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
