import { api } from "@/lib/api/client";
import { API_ENDPOINTS } from "@/lib/api/endpoints";
import { pickString, withOrg } from "@/lib/api/org";

export type GmailStatus = {
  connected: boolean;
  email: string;
  configured: boolean;
};

export type GmailMessage = {
  id: string;
  threadId: string;
  subject: string;
  from: string;
  to: string;
  date: string;
  snippet: string;
  body: string;
  messageId: string;
  references: string;
};

export type GmailSendInput = {
  to: string;
  subject: string;
  body: string;
  cc?: string;
  threadId?: string;
  inReplyTo?: string;
  references?: string;
  replyToMessageId?: string;
};

export type GmailDraftInput = {
  messageId?: string;
  subject?: string;
  instructions?: string;
};

function mapMessage(raw: Record<string, unknown>): GmailMessage {
  return {
    id: pickString(raw, "id"),
    threadId: pickString(raw, "thread_id", "threadId"),
    subject: pickString(raw, "subject"),
    from: pickString(raw, "from"),
    to: pickString(raw, "to"),
    date: pickString(raw, "date"),
    snippet: pickString(raw, "snippet"),
    body: pickString(raw, "body"),
    messageId: pickString(raw, "message_id", "messageId"),
    references: pickString(raw, "references"),
  };
}

export async function fetchGmailStatus(organizationId: string): Promise<GmailStatus> {
  const raw = await api.get<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.email.gmailStatus, organizationId),
  );
  return {
    connected: Boolean(raw.connected),
    email: pickString(raw, "email"),
    configured: Boolean(raw.configured),
  };
}

export async function connectGmail(
  organizationId: string,
): Promise<{ oauthUrl: string; stub: boolean; message?: string }> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.email.gmailConnect, {
    organization_id: organizationId,
  });
  return {
    oauthUrl: pickString(raw, "oauth_url", "oauthUrl"),
    stub: Boolean(raw.stub),
    message: pickString(raw, "message") || undefined,
  };
}

export async function fetchGmailMessages(
  organizationId: string,
  query = "",
): Promise<GmailMessage[]> {
  const suffix = query ? `&q=${encodeURIComponent(query)}` : "";
  const raw = await api.get<Record<string, unknown>[]>(
    `${withOrg(API_ENDPOINTS.email.gmailMessages, organizationId)}${suffix}`,
  );
  return (Array.isArray(raw) ? raw : []).map(mapMessage);
}

export async function fetchGmailMessage(
  organizationId: string,
  messageId: string,
): Promise<GmailMessage> {
  const raw = await api.get<Record<string, unknown>>(
    withOrg(API_ENDPOINTS.email.gmailMessage(messageId), organizationId),
  );
  return mapMessage(raw);
}

export async function sendGmail(
  organizationId: string,
  input: GmailSendInput,
): Promise<{ sent: boolean; id: string }> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.email.gmailSend, {
    organization_id: organizationId,
    to: input.to,
    subject: input.subject,
    body: input.body,
    cc: input.cc ?? "",
    thread_id: input.threadId ?? "",
    in_reply_to: input.inReplyTo ?? "",
    references: input.references ?? "",
    reply_to_message_id: input.replyToMessageId ?? "",
  });
  return { sent: Boolean(raw.sent), id: pickString(raw, "id") };
}

export async function aiDraftGmail(
  organizationId: string,
  input: GmailDraftInput,
): Promise<{ subject: string; body: string }> {
  const raw = await api.post<Record<string, unknown>>(API_ENDPOINTS.email.gmailAiDraft, {
    organization_id: organizationId,
    message_id: input.messageId ?? "",
    subject: input.subject ?? "",
    instructions: input.instructions ?? "",
  });
  return { subject: pickString(raw, "subject"), body: pickString(raw, "body") };
}
