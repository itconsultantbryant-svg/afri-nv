"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createEmployee,
  createLeave,
  decideLeave,
  deleteEmployee,
  fetchEmployees,
  fetchHrSummary,
  fetchLeave,
  updateEmployee,
} from "@/features/hr/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const hrKeys = {
  all: ["hr"] as const,
  summary: (orgId: string) => ["hr", "summary", orgId] as const,
  employees: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["hr", "employees", orgId, filters ?? {}] as const,
  leave: (orgId: string, filters?: Record<string, string | undefined>) =>
    ["hr", "leave", orgId, filters ?? {}] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateHr() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: hrKeys.all });
  };
}

export function useHrSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: hrKeys.summary(orgId),
    queryFn: () => fetchHrSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useEmployees(filters?: { department?: string; status?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: hrKeys.employees(orgId, filters),
    queryFn: () => fetchEmployees(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useLeave(filters?: { status?: string }) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: hrKeys.leave(orgId, filters),
    queryFn: () => fetchLeave(orgId, filters),
    enabled: Boolean(orgId),
  });
}

export function useCreateEmployee() {
  const orgId = useOrgId();
  const invalidate = useInvalidateHr();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createEmployee(orgId, payload),
    onSuccess: () => {
      toast.success("Employee added");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useUpdateEmployee() {
  const orgId = useOrgId();
  const invalidate = useInvalidateHr();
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

export function useDeleteEmployee() {
  const orgId = useOrgId();
  const invalidate = useInvalidateHr();
  return useMutation({
    mutationFn: (id: string) => deleteEmployee(orgId, id),
    onSuccess: () => {
      toast.success("Employee removed");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateLeave() {
  const orgId = useOrgId();
  const invalidate = useInvalidateHr();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createLeave(orgId, payload),
    onSuccess: () => {
      toast.success("Leave request submitted");
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDecideLeave() {
  const orgId = useOrgId();
  const invalidate = useInvalidateHr();
  return useMutation({
    mutationFn: (input: { id: string; decision: "approve" | "reject"; notes?: string }) =>
      decideLeave(orgId, input.id, input.decision, input.notes),
    onSuccess: (item) => {
      toast.success(`Leave ${item.status}`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
