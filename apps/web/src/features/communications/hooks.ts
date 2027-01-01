"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  createChannel,
  fetchChannelMessages,
  fetchChannels,
  fetchContacts,
  fetchDirectThread,
  markThreadRead,
  sendMessage,
} from "@/features/communications/api";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";
import { getErrorMessage } from "@/lib/api/errors";

export const commKeys = {
  all: ["communications"] as const,
  channels: (orgId: string) => ["communications", "channels", orgId] as const,
  contacts: (orgId: string) => ["communications", "direct", orgId] as const,
  thread: (orgId: string, key: string) => ["communications", "thread", orgId, key] as const,
};

function useOrgId(): string {
  return useActiveOrgId() ?? "";
}

function useInvalidate() {
  const queryClient = useQueryClient();
  return () => void queryClient.invalidateQueries({ queryKey: commKeys.all });
}

export function useChannels() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: commKeys.channels(orgId),
    queryFn: () => fetchChannels(orgId),
    enabled: Boolean(orgId),
    refetchInterval: 15_000,
  });
}

export function useContacts() {
  const orgId = useOrgId();
  return useQuery({
    queryKey: commKeys.contacts(orgId),
    queryFn: () => fetchContacts(orgId),
    enabled: Boolean(orgId),
    refetchInterval: 15_000,
  });
}

export function useThreadMessages(threadKey: string | null) {
  const orgId = useOrgId();
  return useQuery({
    queryKey: commKeys.thread(orgId, threadKey ?? ""),
    queryFn: () => {
      if (!threadKey) return Promise.resolve([]);
      if (threadKey.startsWith("channel:")) {
        return fetchChannelMessages(orgId, threadKey.slice("channel:".length));
      }
      return fetchDirectThread(orgId, threadKey.slice("direct:".length));
    },
    enabled: Boolean(orgId && threadKey),
    refetchInterval: 8_000,
  });
}

export function useCreateChannel() {
  const orgId = useOrgId();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (payload: Record<string, unknown>) => createChannel(orgId, payload),
    onSuccess: (channel) => {
      toast.success(`#${channel.name} created`);
      invalidate();
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useSendCommMessage() {
  const orgId = useOrgId();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (payload: { channel_id?: string; recipient_id?: string; body: string }) =>
      sendMessage(orgId, payload),
    onSuccess: () => invalidate(),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}

export function useMarkThreadRead() {
  const orgId = useOrgId();
  return useMutation({
    mutationFn: (payload: { channel_id?: string; user_id?: string }) =>
      markThreadRead(orgId, payload),
  });
}
