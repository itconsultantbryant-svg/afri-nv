import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { withOrg } from "@/lib/api/org";
import type { CommChannel, CommContact, CommMessage } from "@/features/communications/types";

export function fetchChannels(orgId: string): Promise<CommChannel[]> {
  return api.get<CommChannel[]>(withOrg(API_ENDPOINTS.communications.channels, orgId));
}

export function createChannel(
  orgId: string,
  payload: Record<string, unknown>,
): Promise<CommChannel> {
  return api.post<CommChannel>(API_ENDPOINTS.communications.channels, {
    ...payload,
    organization_id: orgId,
  });
}

export function fetchChannelMessages(orgId: string, channelId: string): Promise<CommMessage[]> {
  return api.get<CommMessage[]>(
    withOrg(API_ENDPOINTS.communications.channelMessages(channelId), orgId),
  );
}

export function fetchContacts(orgId: string): Promise<CommContact[]> {
  return api.get<CommContact[]>(withOrg(API_ENDPOINTS.communications.direct, orgId));
}

export function fetchDirectThread(orgId: string, userId: string): Promise<CommMessage[]> {
  return api.get<CommMessage[]>(withOrg(API_ENDPOINTS.communications.directThread(userId), orgId));
}

export function sendMessage(
  orgId: string,
  payload: { channel_id?: string; recipient_id?: string; body: string },
): Promise<CommMessage> {
  return api.post<CommMessage>(API_ENDPOINTS.communications.messages, {
    ...payload,
    organization_id: orgId,
  });
}

export function markThreadRead(
  orgId: string,
  payload: { channel_id?: string; user_id?: string },
): Promise<{ marked_read: number }> {
  return api.post<{ marked_read: number }>(API_ENDPOINTS.communications.read, {
    ...payload,
    organization_id: orgId,
  });
}
