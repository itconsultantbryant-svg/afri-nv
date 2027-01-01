"use client";

import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { Hash, Loader2, Megaphone, Plus, Send, Video, X } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { VoiceInputButton } from "@/features/assistant/components/voice-input-button";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import {
  useChannels,
  useContacts,
  useCreateChannel,
  useMarkThreadRead,
  useSendCommMessage,
  useThreadMessages,
} from "@/features/communications/hooks";
import type { CommThread } from "@/features/communications/types";
import { EmptyState } from "@/features/finance/components/finance-ui";
import { ROUTES } from "@/lib/constants";
import { cn } from "@/lib/utils/cn";
import { useQueryClient } from "@tanstack/react-query";
import { commKeys } from "@/features/communications/hooks";
import { useActiveOrgId } from "@/features/finance/hooks/use-finance";

function formatTime(iso: string | null, timeZone?: string): string {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      ...(timeZone ? { timeZone } : {}),
    });
  } catch {
    return new Date(iso).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }
}

export function CommunicationsWorkspace() {
  const user = useAuthStore((s) => s.user);
  const orgTimezone = useAuthStore((s) => s.organization?.timezone);
  const orgId = useActiveOrgId() ?? "";
  const queryClient = useQueryClient();

  const channels = useChannels();
  const contacts = useContacts();
  const createChannel = useCreateChannel();
  const sendMessage = useSendCommMessage();
  const markRead = useMarkThreadRead();

  const [thread, setThread] = useState<CommThread | null>(null);
  const [draft, setDraft] = useState("");
  const [showChannelForm, setShowChannelForm] = useState(false);
  const [channelForm, setChannelForm] = useState({
    name: "",
    kind: "general",
    department: "",
  });

  const threadKey = useMemo(() => {
    if (!thread) return null;
    return thread.type === "channel"
      ? `channel:${thread.channel.id}`
      : `direct:${thread.contact.user_id}`;
  }, [thread]);

  const messages = useThreadMessages(threadKey);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Default to #general once channels load.
  useEffect(() => {
    if (thread || !channels.data?.length) return;
    const general = channels.data.find((c) => c.name === "general") ?? channels.data[0];
    if (general) setThread({ type: "channel", channel: general });
  }, [channels.data, thread]);

  // Keep selected channel object fresh (unread counts change on poll).
  useEffect(() => {
    if (
      thread?.type === "channel" &&
      channels.data &&
      !channels.data.some((c) => c.id === thread.channel.id)
    ) {
      setThread(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [channels.data]);

  // Mark thread read when opened.
  useEffect(() => {
    if (!threadKey || !orgId) return;
    const payload =
      thread?.type === "channel"
        ? { channel_id: thread.channel.id }
        : thread?.type === "direct"
          ? { user_id: thread.contact.user_id }
          : null;
    if (!payload) return;
    markRead.mutate(payload, {
      onSuccess: () => {
        void queryClient.invalidateQueries({ queryKey: commKeys.channels(orgId) });
        void queryClient.invalidateQueries({ queryKey: commKeys.contacts(orgId) });
      },
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [threadKey]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.data?.length]);

  function submitMessage(event: FormEvent) {
    event.preventDefault();
    const body = draft.trim();
    if (!body || !thread || sendMessage.isPending) return;
    sendMessage.mutate(
      thread.type === "channel"
        ? { channel_id: thread.channel.id, body }
        : { recipient_id: thread.contact.user_id, body },
      { onSuccess: () => setDraft("") },
    );
  }

  function submitChannel(event: FormEvent) {
    event.preventDefault();
    createChannel.mutate(
      {
        name: channelForm.name.trim(),
        kind: channelForm.kind,
        department: channelForm.department.trim() || undefined,
      },
      {
        onSuccess: () => {
          setShowChannelForm(false);
          setChannelForm({ name: "", kind: "general", department: "" });
        },
      },
    );
  }

  const headerTitle =
    thread?.type === "channel"
      ? `#${thread.channel.name}`
      : thread?.type === "direct"
        ? thread.contact.name
        : "Select a conversation";
  const headerSub =
    thread?.type === "channel"
      ? thread.channel.kind === "announcement"
        ? "Official announcements — posted by owners/admins"
        : thread.channel.department || "Channel"
      : thread?.type === "direct"
        ? `${thread.contact.email} · ${thread.contact.role}`
        : "";

  return (
    <div className="space-y-4">
      <PageHeader
        title="Communications"
        description="Announcements, team channels, and direct messages for your organization. Direct messages and announcements also appear in your notifications."
        actions={
          <Button variant="outline" size="sm" onClick={() => setShowChannelForm((v) => !v)}>
            <Plus className="mr-1.5 h-4 w-4" /> New channel
          </Button>
        }
      />

      <Link
        href={ROUTES.meetings}
        className="border-border bg-card hover:bg-muted/50 flex items-center gap-3 rounded-xl border p-4 text-sm transition-colors"
      >
        <Video className="text-primary h-5 w-5" />
        <span className="flex-1">
          <span className="font-medium">Meetings & calendar</span>
          <span className="text-muted-foreground block text-xs">
            Schedule meetings, booking links, and reminders in the Meetings module.
          </span>
        </span>
        <span className="text-primary text-xs font-medium">Open Meetings →</span>
      </Link>

      {showChannelForm ? (
        <form
          onSubmit={submitChannel}
          className="border-border bg-card space-y-4 rounded-xl border p-5"
        >
          <div className="flex items-center justify-between">
            <h2 className="font-display font-semibold">Create channel</h2>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setShowChannelForm(false)}
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            <div className="space-y-1.5">
              <Label>Name *</Label>
              <Input
                required
                value={channelForm.name}
                onChange={(e) => setChannelForm({ ...channelForm, name: e.target.value })}
                placeholder="e.g. finance"
              />
            </div>
            <div className="space-y-1.5">
              <Label>Type</Label>
              <Select
                value={channelForm.kind}
                onChange={(e) => setChannelForm({ ...channelForm, kind: e.target.value })}
              >
                <option value="general">General</option>
                <option value="department">Department</option>
              </Select>
            </div>
            {channelForm.kind === "department" ? (
              <div className="space-y-1.5">
                <Label>Department name</Label>
                <Input
                  value={channelForm.department}
                  onChange={(e) => setChannelForm({ ...channelForm, department: e.target.value })}
                  placeholder="Finance"
                />
              </div>
            ) : null}
          </div>
          <Button type="submit" disabled={createChannel.isPending || !channelForm.name.trim()}>
            {createChannel.isPending ? "Creating…" : "Create channel"}
          </Button>
        </form>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-[300px_1fr]">
        <aside className="border-border bg-card space-y-4 rounded-xl border p-3">
          <section>
            <h3 className="text-muted-foreground px-1 pb-1.5 text-xs font-semibold uppercase tracking-wide">
              Channels
            </h3>
            {channels.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-11 w-full" />
                <Skeleton className="h-11 w-full" />
              </div>
            ) : (
              <ul className="space-y-1">
                {(channels.data ?? []).map((channel) => {
                  const active = thread?.type === "channel" && thread.channel.id === channel.id;
                  return (
                    <li key={channel.id}>
                      <button
                        type="button"
                        onClick={() => setThread({ type: "channel", channel })}
                        className={cn(
                          "w-full rounded-lg px-3 py-2 text-left transition-colors",
                          active ? "bg-primary/10" : "hover:bg-muted",
                        )}
                      >
                        <span className="flex items-center gap-1.5 text-sm font-medium">
                          {channel.kind === "announcement" ? (
                            <Megaphone className="h-3.5 w-3.5 shrink-0" />
                          ) : (
                            <Hash className="h-3.5 w-3.5 shrink-0" />
                          )}
                          <span className="truncate">{channel.name}</span>
                          {channel.unread_count > 0 ? (
                            <Badge className="ml-auto h-5 min-w-5 justify-center px-1">
                              {channel.unread_count}
                            </Badge>
                          ) : null}
                        </span>
                        <span className="text-muted-foreground mt-0.5 block truncate text-xs">
                          {channel.last_message
                            ? `${channel.last_message.sender_name}: ${channel.last_message.body}`
                            : channel.description || "No messages yet"}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section>
            <h3 className="text-muted-foreground px-1 pb-1.5 text-xs font-semibold uppercase tracking-wide">
              Direct messages
            </h3>
            {contacts.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-11 w-full" />
                <Skeleton className="h-11 w-full" />
              </div>
            ) : (contacts.data ?? []).length === 0 ? (
              <p className="text-muted-foreground px-1 text-xs">
                No other members yet. Invite teammates from Settings.
              </p>
            ) : (
              <ul className="space-y-1">
                {(contacts.data ?? []).map((contact) => {
                  const active =
                    thread?.type === "direct" && thread.contact.user_id === contact.user_id;
                  return (
                    <li key={contact.user_id}>
                      <button
                        type="button"
                        onClick={() => setThread({ type: "direct", contact })}
                        className={cn(
                          "w-full rounded-lg px-3 py-2 text-left transition-colors",
                          active ? "bg-primary/10" : "hover:bg-muted",
                        )}
                      >
                        <span className="flex items-center gap-1.5 text-sm font-medium">
                          <span className="truncate">{contact.name}</span>
                          {contact.unread_count > 0 ? (
                            <Badge className="ml-auto h-5 min-w-5 justify-center px-1">
                              {contact.unread_count}
                            </Badge>
                          ) : null}
                        </span>
                        <span className="text-muted-foreground mt-0.5 block truncate text-xs">
                          {contact.last_message || `${contact.email} · ${contact.role}`}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </aside>

        <section className="border-border bg-card flex min-h-[480px] flex-col rounded-xl border">
          <header className="border-border border-b p-4">
            <h2 className="font-display font-semibold">{headerTitle}</h2>
            {headerSub ? <p className="text-muted-foreground text-xs">{headerSub}</p> : null}
          </header>

          <div className="flex-1 space-y-3 overflow-y-auto p-4">
            {!thread ? (
              <EmptyState
                title="Pick a channel or person"
                description="Conversations are organization-scoped — only members of this workspace can see them."
              />
            ) : messages.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-12 w-2/3" />
                <Skeleton className="ml-auto h-12 w-2/3" />
              </div>
            ) : (messages.data ?? []).length === 0 ? (
              <EmptyState
                title="No messages yet"
                description="Say hello — your team will see unread badges and a notification."
              />
            ) : (
              (messages.data ?? []).map((message) => {
                const own = message.sender_id === user?.id;
                return (
                  <div key={message.id} className={cn("flex", own && "justify-end")}>
                    <div
                      className={cn(
                        "max-w-[80%] rounded-2xl px-3.5 py-2.5 text-sm",
                        own
                          ? "bg-primary text-primary-foreground"
                          : "border-border bg-muted/50 border",
                      )}
                    >
                      {!own ? (
                        <p className="mb-0.5 text-xs font-semibold">
                          {message.sender_name}
                          <span className="text-muted-foreground ml-2 font-normal">
                            {formatTime(message.created_at, orgTimezone)}
                          </span>
                        </p>
                      ) : (
                        <p className="mb-0.5 text-right text-[11px] opacity-70">
                          {formatTime(message.created_at, orgTimezone)}
                        </p>
                      )}
                      <p className="whitespace-pre-wrap">{message.body}</p>
                    </div>
                  </div>
                );
              })
            )}
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={submitMessage} className="border-border border-t p-3">
            {thread?.type === "channel" && thread.channel.kind === "announcement" ? (
              <p className="text-muted-foreground pb-2 text-xs">
                Announcements can only be posted by owners and admins.
              </p>
            ) : null}
            <div className="flex items-end gap-2">
              <Textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    submitMessage(e);
                  }
                }}
                placeholder={
                  thread
                    ? `Message ${thread.type === "channel" ? `#${thread.channel.name}` : thread.contact.name}…`
                    : "Select a conversation first…"
                }
                disabled={!thread}
                className="min-h-[52px] resize-none"
                aria-label="Message"
              />
              <VoiceInputButton
                disabled={!thread || sendMessage.isPending}
                onTranscript={(text) => setDraft(draft ? `${draft} ${text}` : text)}
              />
              <Button
                type="submit"
                disabled={!thread || !draft.trim() || sendMessage.isPending}
                aria-label="Send message"
              >
                {sendMessage.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </Button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
