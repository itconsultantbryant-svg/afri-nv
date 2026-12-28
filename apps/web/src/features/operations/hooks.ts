"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createAsset,
  createContract,
  createDepartment,
  createLicense,
  createObjective,
  deleteAsset,
  deleteContract,
  deleteDepartment,
  deleteLicense,
  deleteObjective,
  fetchAssets,
  fetchContracts,
  fetchDepartments,
  fetchLicenses,
  fetchObjectives,
  fetchOperationsSummary,
  updateAsset,
  updateContract,
  updateDepartment,
  updateLicense,
  updateObjective,
} from "@/features/operations/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const operationsKeys = {
  all: ["operations"] as const,
  summary: (orgId: string) => ["operations", "summary", orgId] as const,
  departments: (orgId: string) => ["operations", "departments", orgId] as const,
  assets: (orgId: string) => ["operations", "assets", orgId] as const,
  licenses: (orgId: string) => ["operations", "licenses", orgId] as const,
  contracts: (orgId: string) => ["operations", "contracts", orgId] as const,
  objectives: (orgId: string) => ["operations", "objectives", orgId] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidate() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: operationsKeys.all });
  };
}

export function useOperationsSummary() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.summary(orgId),
    queryFn: () => fetchOperationsSummary(orgId),
    enabled: Boolean(orgId),
  });
}

export function useDepartments() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.departments(orgId),
    queryFn: () => fetchDepartments(orgId),
    enabled: Boolean(orgId),
  });
}

export function useAssets() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.assets(orgId),
    queryFn: () => fetchAssets(orgId),
    enabled: Boolean(orgId),
  });
}

export function useLicenses() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.licenses(orgId),
    queryFn: () => fetchLicenses(orgId),
    enabled: Boolean(orgId),
  });
}

export function useContracts() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.contracts(orgId),
    queryFn: () => fetchContracts(orgId),
    enabled: Boolean(orgId),
  });
}

export function useObjectives() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: operationsKeys.objectives(orgId),
    queryFn: () => fetchObjectives(orgId),
    enabled: Boolean(orgId),
  });
}

type MutationConfig = {
  successMessage: string;
  onDone?: () => void;
};

function useOperationMutation<TInput, TResult>(
  fn: (orgId: string, input: TInput) => Promise<TResult>,
  config: MutationConfig,
) {
  const orgId = useOrgId();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (input: TInput) => fn(orgId, input),
    onSuccess: () => {
      toast.success(config.successMessage);
      config.onDone?.();
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useCreateDepartment(onDone?: () => void) {
  return useOperationMutation<Record<string, unknown>, unknown>(
    (orgId, payload) => createDepartment(orgId, payload),
    { successMessage: "Department created", onDone },
  );
}

export function useUpdateDepartment() {
  return useOperationMutation<{ id: string; payload: Record<string, unknown> }, unknown>(
    (orgId, input) => updateDepartment(orgId, input.id, input.payload),
    { successMessage: "Department updated" },
  );
}

export function useDeleteDepartment() {
  return useOperationMutation<string, void>((orgId, id) => deleteDepartment(orgId, id), {
    successMessage: "Department deleted",
  });
}

export function useCreateAsset(onDone?: () => void) {
  return useOperationMutation<Record<string, unknown>, unknown>(
    (orgId, payload) => createAsset(orgId, payload),
    { successMessage: "Asset created", onDone },
  );
}

export function useUpdateAsset() {
  return useOperationMutation<{ id: string; payload: Record<string, unknown> }, unknown>(
    (orgId, input) => updateAsset(orgId, input.id, input.payload),
    { successMessage: "Asset updated" },
  );
}

export function useDeleteAsset() {
  return useOperationMutation<string, void>((orgId, id) => deleteAsset(orgId, id), {
    successMessage: "Asset deleted",
  });
}

export function useCreateLicense(onDone?: () => void) {
  return useOperationMutation<Record<string, unknown>, unknown>(
    (orgId, payload) => createLicense(orgId, payload),
    { successMessage: "Software license created", onDone },
  );
}

export function useUpdateLicense() {
  return useOperationMutation<{ id: string; payload: Record<string, unknown> }, unknown>(
    (orgId, input) => updateLicense(orgId, input.id, input.payload),
    { successMessage: "Software license updated" },
  );
}

export function useDeleteLicense() {
  return useOperationMutation<string, void>((orgId, id) => deleteLicense(orgId, id), {
    successMessage: "Software license deleted",
  });
}

export function useCreateContract(onDone?: () => void) {
  return useOperationMutation<Record<string, unknown>, unknown>(
    (orgId, payload) => createContract(orgId, payload),
    { successMessage: "Contract created", onDone },
  );
}

export function useUpdateContract() {
  return useOperationMutation<{ id: string; payload: Record<string, unknown> }, unknown>(
    (orgId, input) => updateContract(orgId, input.id, input.payload),
    { successMessage: "Contract updated" },
  );
}

export function useDeleteContract() {
  return useOperationMutation<string, void>((orgId, id) => deleteContract(orgId, id), {
    successMessage: "Contract deleted",
  });
}

export function useCreateObjective(onDone?: () => void) {
  return useOperationMutation<Record<string, unknown>, unknown>(
    (orgId, payload) => createObjective(orgId, payload),
    { successMessage: "Business objective created", onDone },
  );
}

export function useUpdateObjective() {
  return useOperationMutation<{ id: string; payload: Record<string, unknown> }, unknown>(
    (orgId, input) => updateObjective(orgId, input.id, input.payload),
    { successMessage: "Business objective updated" },
  );
}

export function useDeleteObjective() {
  return useOperationMutation<string, void>((orgId, id) => deleteObjective(orgId, id), {
    successMessage: "Business objective deleted",
  });
}
