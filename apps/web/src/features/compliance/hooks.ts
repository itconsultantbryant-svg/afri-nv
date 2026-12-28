"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createComplianceRecord,
  deleteComplianceRecord,
  fetchComplianceRecords,
  fetchComplianceSummary,
  updateComplianceRecord,
} from "@/features/compliance/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const complianceKeys = {
  all: ["compliance"] as const,
  summary: (orgId: string) => ["compliance", "summary", orgId] as const,
  records: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["compliance", "records", orgId, filters ?? {}] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateCompliance() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: complianceKeys.all });
  };
}

export function useComplianceSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: complianceKeys.summary(orgId),
    queryFn: () => fetchComplianceSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useComplianceRecords(filters?: {
  category?: string;
  status?: string;
  riskLevel?: string;
}) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: complianceKeys.records(orgId, filters),
    queryFn: () => fetchComplianceRecords(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useCreateComplianceRecord() {
  const orgId = useOrgId();
  const invalidate = useInvalidateCompliance();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createComplianceRecord(orgId, payload),
    onSuccess: () => {
      toast.success("Compliance record created");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateComplianceRecord() {
  const orgId = useOrgId();
  const invalidate = useInvalidateCompliance();
  return useMutation({
    mutationFn: (input: { id: string; payload: Record<string, unknown> }) =>
      updateComplianceRecord(orgId, input.id, input.payload),
    onSuccess: () => {
      toast.success("Compliance record updated");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDeleteComplianceRecord() {
  const orgId = useOrgId();
  const invalidate = useInvalidateCompliance();
  return useMutation({
    mutationFn: (id: string) => deleteComplianceRecord(orgId, id),
    onSuccess: () => {
      toast.success("Compliance record deleted");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
