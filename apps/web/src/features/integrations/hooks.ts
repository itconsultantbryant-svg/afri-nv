"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  connectIntegration,
  disconnectIntegration,
  fetchIntegrationEvents,
  fetchIntegrationsCatalog,
  testIntegration,
} from "@/features/integrations/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const integrationKeys = {
  all: ["integrations"] as const,
  catalog: (orgId: string) => ["integrations", "catalog", orgId] as const,
  events: (orgId: string, provider?: string) =>
    ["integrations", "events", orgId, provider ?? ""] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidateIntegrations() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: integrationKeys.all });
  };
}

export function useIntegrationsCatalog() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: integrationKeys.catalog(orgId),
    queryFn: () => fetchIntegrationsCatalog(orgId),
    enabled: Boolean(orgId),
  });
}

export function useIntegrationEvents(provider?: string) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: integrationKeys.events(orgId, provider),
    queryFn: () => fetchIntegrationEvents(orgId, provider),
    enabled: Boolean(orgId),
  });
}

export function useConnectIntegration() {
  const orgId = useOrgId();
  const invalidate = useInvalidateIntegrations();
  return useMutation({
    mutationFn: (payload: {
      provider: string;
      config?: Record<string, unknown>;
      credentials?: Record<string, unknown>;
    }) => connectIntegration(orgId, payload),
    onSuccess: (connection) => {
      toast.success(`${connection.display_name || connection.provider} connected`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useTestIntegration() {
  const orgId = useOrgId();
  const invalidate = useInvalidateIntegrations();
  return useMutation({
    mutationFn: (input: { provider: string; name: string }) =>
      testIntegration(orgId, input.provider).then((result) => ({
        ...result,
        name: input.name,
      })),
    onSuccess: (result) => {
      if (result.ok) toast.success(`${result.name} connection check passed`);
      else toast.error(`${result.name}: ${result.errors.join(", ") || "check failed"}`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useDisconnectIntegration() {
  const orgId = useOrgId();
  const invalidate = useInvalidateIntegrations();
  return useMutation({
    mutationFn: (input: { provider: string; name: string }) =>
      disconnectIntegration(orgId, input.provider).then((connection) => ({
        ...connection,
        name: input.name,
      })),
    onSuccess: (connection) => {
      toast.success(`${connection.name || connection.display_name} disconnected`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
