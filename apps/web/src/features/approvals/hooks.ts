"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  decideApprovalItem,
  fetchApprovalItems,
  fetchApprovalSummary,
} from "@/features/approvals/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const approvalsKeys = {
  all: ["approvals"] as const,
  list: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["approvals", "list", orgId, filters ?? {}] as const,
  summary: (orgId: string) => ["approvals", "summary", orgId] as const,
};

export function useApprovalItems(filters?: { status?: string; source?: string }) {
  const orgId = useActiveOrgId() ?? "";
  return useQuery({
    queryKey: approvalsKeys.list(orgId, filters),
    queryFn: () => fetchApprovalItems(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useApprovalSummary() {
  const orgId = useActiveOrgId() ?? "";
  return useQuery({
    queryKey: approvalsKeys.summary(orgId),
    queryFn: () => fetchApprovalSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useDecideApproval() {
  const orgId = useActiveOrgId() ?? "";
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: {
      source: string;
      recordId: string;
      decision: "approve" | "reject";
      notes: string;
    }) => decideApprovalItem(orgId, input.source, input.recordId, input.decision, input.notes),
    onSuccess: (_item, input) => {
      toast.success(input.decision === "approve" ? "Request approved" : "Request rejected");
      void queryClient.invalidateQueries({ queryKey: approvalsKeys.all });
      void queryClient.invalidateQueries({ queryKey: ["finance"] });
      void queryClient.invalidateQueries({ queryKey: ["agents"] });
      void queryClient.invalidateQueries({ queryKey: ["hr"] });
      void queryClient.invalidateQueries({ queryKey: ["procurement"] });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
