"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  aiDraftGmail,
  connectGmail,
  fetchGmailMessage,
  fetchGmailMessages,
  fetchGmailStatus,
  sendGmail,
  type GmailDraftInput,
  type GmailSendInput,
} from "@/features/email/api/email-api";
import { useActiveOrganizationId } from "@/features/organizations/hooks/use-organizations";
import { getErrorMessage } from "@/lib/api/errors";

export const emailKeys = {
  all: ["email"] as const,
  status: (orgId: string | null) => [...emailKeys.all, "status", orgId] as const,
  messages: (orgId: string | null, query: string) =>
    [...emailKeys.all, "messages", orgId, query] as const,
  message: (orgId: string | null, id: string | null) =>
    [...emailKeys.all, "message", orgId, id] as const,
};

export function useGmailStatus() {
  const orgId = useActiveOrganizationId();
  return useQuery({
    queryKey: emailKeys.status(orgId),
    queryFn: () => fetchGmailStatus(orgId as string),
    enabled: Boolean(orgId),
    retry: false,
  });
}

export function useGmailMessages(query: string, enabled = true) {
  const orgId = useActiveOrganizationId();
  return useQuery({
    queryKey: emailKeys.messages(orgId, query),
    queryFn: () => fetchGmailMessages(orgId as string, query),
    enabled: Boolean(orgId) && enabled,
    retry: false,
  });
}

export function useGmailMessage(messageId: string | null) {
  const orgId = useActiveOrganizationId();
  return useQuery({
    queryKey: emailKeys.message(orgId, messageId),
    queryFn: () => fetchGmailMessage(orgId as string, messageId as string),
    enabled: Boolean(orgId && messageId),
    retry: false,
  });
}

export function useConnectGmail() {
  const orgId = useActiveOrganizationId();
  return useMutation({
    mutationFn: () => connectGmail(orgId as string),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useSendGmail() {
  const orgId = useActiveOrganizationId();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: GmailSendInput) => sendGmail(orgId as string, input),
    onSuccess: () => {
      toast.success("Email sent");
      void queryClient.invalidateQueries({ queryKey: emailKeys.all });
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useAiDraftGmail() {
  const orgId = useActiveOrganizationId();
  return useMutation({
    mutationFn: (input: GmailDraftInput) => aiDraftGmail(orgId as string, input),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
