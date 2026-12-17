"use client";

import { useMemo, useState } from "react";
import { Loader2, Mail, RefreshCw, Send, Sparkles } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useAiDraftGmail,
  useConnectGmail,
  useGmailMessage,
  useGmailMessages,
  useGmailStatus,
  useSendGmail,
} from "@/features/email/hooks/use-email";
import { toast } from "sonner";

function emailAddress(value: string): string {
  const match = /<([^>]+)>/.exec(value);
  return (match ? match[1] : value).trim();
}

export function EmailWorkspace() {
  const { data: status, isLoading } = useGmailStatus();
  const connect = useConnectGmail();
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const {
    data: messages = [],
    isFetching,
    refetch,
  } = useGmailMessages(query, Boolean(status?.connected));
  const { data: message, isLoading: messageLoading } = useGmailMessage(selectedId);
  const send = useSendGmail();
  const aiDraft = useAiDraftGmail();
  const [reply, setReply] = useState("");
  const [composeOpen, setComposeOpen] = useState(false);
  const [compose, setCompose] = useState({ to: "", subject: "", body: "" });

  const connected = Boolean(status?.connected);
  const replySubject = useMemo(
    () => (message?.subject ? `Re: ${message.subject}` : ""),
    [message?.subject],
  );

  if (isLoading) {
    return (
      <div>
        <PageHeader title="Email" description="Read, draft, and send with AI using Gmail." />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    );
  }

  if (!connected) {
    return (
      <div>
        <PageHeader
          title="Email"
          description="Read, draft, and send with AI using your Gmail account."
        />
        <section className="border-border bg-card rounded-xl border p-8 text-center">
          <Mail className="text-primary mx-auto h-8 w-8" aria-hidden />
          <h2 className="mt-3 text-lg font-semibold">Connect your Gmail</h2>
          <p className="text-muted-foreground mx-auto mt-1 max-w-md text-sm">
            Novixa can then read your inbox, draft replies with AI, and send email for you. You stay
            in control: nothing is sent without your approval.
          </p>
          <Button
            className="mt-5"
            disabled={connect.isPending}
            onClick={() =>
              connect.mutate(undefined, {
                onSuccess: (data) => {
                  if (data.stub || !data.oauthUrl) {
                    toast.error(data.message ?? "Gmail is not configured yet.");
                    return;
                  }
                  window.location.href = data.oauthUrl;
                },
              })
            }
          >
            {connect.isPending ? (
              <>
                <Loader2 className="animate-spin" aria-hidden />
                Opening Google…
              </>
            ) : (
              "Connect Gmail"
            )}
          </Button>
          {status?.configured === false ? (
            <p className="text-muted-foreground mt-3 text-xs">
              Gmail is not configured on this deployment yet.
            </p>
          ) : null}
        </section>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Email"
        description={`Signed in as ${status?.email || "your Gmail account"}.`}
        actions={
          <Button variant="outline" onClick={() => setComposeOpen((value) => !value)}>
            <Mail className="h-4 w-4" aria-hidden />
            {composeOpen ? "Close compose" : "Compose"}
          </Button>
        }
      />

      {composeOpen ? (
        <section className="border-border bg-card mb-6 space-y-3 rounded-xl border p-5">
          <h2 className="font-display text-lg font-semibold">New email</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="compose-to">To</Label>
              <Input
                id="compose-to"
                type="email"
                value={compose.to}
                onChange={(event) => setCompose({ ...compose, to: event.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="compose-subject">Subject</Label>
              <Input
                id="compose-subject"
                value={compose.subject}
                onChange={(event) => setCompose({ ...compose, subject: event.target.value })}
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="compose-body">Message</Label>
            <Textarea
              id="compose-body"
              rows={6}
              value={compose.body}
              onChange={(event) => setCompose({ ...compose, body: event.target.value })}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              disabled={aiDraft.isPending}
              onClick={() =>
                aiDraft.mutate(
                  {
                    subject: compose.subject,
                    instructions:
                      "Write a professional email. Context: " + (compose.body || compose.subject),
                  },
                  {
                    onSuccess: (draft) =>
                      setCompose((current) => ({
                        ...current,
                        subject: current.subject || draft.subject,
                        body: draft.body,
                      })),
                  },
                )
              }
            >
              {aiDraft.isPending ? (
                <Loader2 className="animate-spin" aria-hidden />
              ) : (
                <Sparkles aria-hidden />
              )}
              Draft with AI
            </Button>
            <Button
              disabled={send.isPending || !compose.to || !compose.subject || !compose.body}
              onClick={() =>
                send.mutate(
                  { to: compose.to, subject: compose.subject, body: compose.body },
                  {
                    onSuccess: () => {
                      setCompose({ to: "", subject: "", body: "" });
                      setComposeOpen(false);
                    },
                  },
                )
              }
            >
              <Send aria-hidden />
              Send
            </Button>
          </div>
        </section>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-[0.95fr_1.05fr]">
        <section className="border-border bg-card rounded-xl border p-4">
          <div className="flex items-center gap-2">
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search mail (in:inbox, from:…)"
              aria-label="Search mail"
            />
            <Button
              variant="outline"
              size="icon"
              onClick={() => void refetch()}
              aria-label="Refresh inbox"
            >
              <RefreshCw className={isFetching ? "h-4 w-4 animate-spin" : "h-4 w-4"} />
            </Button>
          </div>
          {messages.length === 0 ? (
            <EmptyState
              icon={Mail}
              title="No messages"
              description="Your inbox is empty or nothing matches the search."
              className="py-10"
            />
          ) : (
            <ul className="divide-border mt-3 divide-y">
              {messages.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedId(item.id);
                      setReply("");
                    }}
                    className={`hover:bg-muted/60 w-full px-2 py-3 text-left transition ${
                      selectedId === item.id ? "bg-muted/70" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-medium">
                        {item.subject || "(no subject)"}
                      </p>
                      <span className="text-muted-foreground shrink-0 text-[11px]">
                        {item.date.slice(0, 16)}
                      </span>
                    </div>
                    <p className="text-muted-foreground truncate text-xs">{item.from}</p>
                    <p className="text-muted-foreground mt-0.5 line-clamp-2 text-xs">
                      {item.snippet}
                    </p>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="border-border bg-card rounded-xl border p-4">
          {!selectedId ? (
            <EmptyState
              icon={Mail}
              title="Select a message"
              description="Open an email to read it, draft a reply with AI, and send."
              className="py-16"
            />
          ) : messageLoading || !message ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <div className="space-y-4">
              <header className="border-border border-b pb-3">
                <h2 className="text-lg font-semibold">{message.subject || "(no subject)"}</h2>
                <p className="text-muted-foreground mt-1 text-xs">
                  {message.from} · {message.date}
                </p>
              </header>
              <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap font-sans text-sm leading-relaxed">
                {message.body.slice(0, 12000) || message.snippet}
              </pre>
              <div className="border-border border-t pt-3">
                <div className="flex items-center justify-between gap-2">
                  <Label htmlFor="reply-body">Reply</Label>
                  <Badge variant="secondary">{replySubject || "Reply"}</Badge>
                </div>
                <Textarea
                  id="reply-body"
                  rows={5}
                  className="mt-2"
                  value={reply}
                  onChange={(event) => setReply(event.target.value)}
                  placeholder="Write your reply, or let AI draft it."
                />
                <div className="mt-2 flex flex-wrap gap-2">
                  <Button
                    variant="outline"
                    disabled={aiDraft.isPending}
                    onClick={() =>
                      aiDraft.mutate(
                        { messageId: message.id },
                        { onSuccess: (draft) => setReply(draft.body) },
                      )
                    }
                  >
                    {aiDraft.isPending ? (
                      <Loader2 className="animate-spin" aria-hidden />
                    ) : (
                      <Sparkles aria-hidden />
                    )}
                    Draft with AI
                  </Button>
                  <Button
                    disabled={!reply.trim() || send.isPending}
                    onClick={() =>
                      send.mutate(
                        {
                          to: emailAddress(message.from),
                          subject: replySubject,
                          body: reply,
                          threadId: message.threadId,
                          inReplyTo: message.messageId,
                          references: message.references,
                          replyToMessageId: message.id,
                        },
                        { onSuccess: () => setReply("") },
                      )
                    }
                  >
                    <Send aria-hidden />
                    Send reply
                  </Button>
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
