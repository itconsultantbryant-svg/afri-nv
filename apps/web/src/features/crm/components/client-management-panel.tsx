"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CalendarClock,
  HeartHandshake,
  Lightbulb,
  PhoneCall,
  Star,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  useClientInsights,
  useCreateCall,
  useCreateFeedback,
  useFeedback,
  useRecommendations,
} from "@/features/crm/hooks/use-crm";
import type { Company, Contact, CrmActivity, Opportunity } from "@/features/crm/types";
import { formatDate, formatRelative } from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";

const selectClass =
  "border-border bg-background text-foreground h-10 w-full rounded-md border px-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30";

type ClientManagementPanelProps = {
  contacts: Contact[];
  companies: Company[];
  opportunities: Opportunity[];
  activities: CrmActivity[];
};

export function ClientManagementPanel({
  contacts,
  companies,
  opportunities,
  activities,
}: ClientManagementPanelProps) {
  const [selectedContactId, setSelectedContactId] = useState<string>("");
  const [callSubject, setCallSubject] = useState("Client check-in call");
  const [callDirection, setCallDirection] = useState("outbound");
  const [callOutcome, setCallOutcome] = useState("interested");
  const [callDuration, setCallDuration] = useState("");
  const [callNotes, setCallNotes] = useState("");
  const [followUpDue, setFollowUpDue] = useState("");
  const [markCompleted, setMarkCompleted] = useState(true);
  const [feedbackRating, setFeedbackRating] = useState("5");
  const [feedbackSource, setFeedbackSource] = useState("call");
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackFollowUp, setFeedbackFollowUp] = useState(false);

  const createCall = useCreateCall();
  const createFeedback = useCreateFeedback();
  const { data: feedback = [] } = useFeedback(selectedContactId || null);
  const { data: insights, isLoading: insightsLoading } = useClientInsights(
    selectedContactId || null,
  );
  const { data: recommendations = [] } = useRecommendations();

  useEffect(() => {
    if (!selectedContactId && contacts[0]) {
      setSelectedContactId(contacts[0].id);
    }
  }, [contacts, selectedContactId]);

  const selectedContact = contacts.find((item) => item.id === selectedContactId) ?? contacts[0];
  const selectedCompany =
    companies.find((item) => item.id === selectedContact?.companyId) ??
    companies.find((item) => item.id === insights?.company?.id) ??
    null;
  const contactOpportunities = useMemo(
    () =>
      opportunities.filter(
        (item) =>
          item.contactId === selectedContact?.id ||
          (selectedContact?.companyId && item.companyId === selectedContact.companyId),
      ),
    [opportunities, selectedContact],
  );
  const contactActivities = useMemo(
    () =>
      activities.filter(
        (item) =>
          item.contactId === selectedContact?.id ||
          (selectedContact?.companyId && item.companyId === selectedContact.companyId),
      ),
    [activities, selectedContact],
  );
  const recentCalls = (insights?.recentActivities ?? contactActivities).filter(
    (item) => item.type === "call",
  );
  const recentFeedback = insights?.recentFeedback.length ? insights.recentFeedback : feedback;
  const visibleRecommendations = useMemo(() => {
    const pool = [
      ...(insights?.recommendations ?? []),
      ...recommendations.filter((item) => item.contactId === selectedContact?.id),
    ];
    const seen = new Set<string>();
    return pool
      .filter((item) => {
        const key = `${item.type}:${item.title}`;
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .slice(0, 5);
  }, [insights, recommendations, selectedContact]);

  function submitCall(event: React.FormEvent) {
    event.preventDefault();
    if (!selectedContact) return;
    createCall.mutate(
      {
        subject: callSubject.trim() || "Client call",
        contact_id: selectedContact.id,
        company_id: selectedContact.companyId,
        opportunity_id: contactOpportunities[0]?.id ?? null,
        direction: callDirection,
        outcome: callOutcome,
        notes: callNotes.trim(),
        duration_minutes: callDuration ? Number(callDuration) : null,
        due_at: followUpDue ? new Date(followUpDue).toISOString() : null,
        completed_at: markCompleted ? new Date().toISOString() : null,
      },
      {
        onSuccess: () => {
          setCallNotes("");
          setCallDuration("");
          setFollowUpDue("");
        },
      },
    );
  }

  function submitFeedback(event: React.FormEvent) {
    event.preventDefault();
    if (!selectedContact || !feedbackComment.trim()) return;
    createFeedback.mutate(
      {
        contact_id: selectedContact.id,
        company_id: selectedContact.companyId,
        opportunity_id: contactOpportunities[0]?.id ?? null,
        source: feedbackSource,
        rating: feedbackRating ? Number(feedbackRating) : null,
        comment: feedbackComment.trim(),
        follow_up_required: feedbackFollowUp,
      },
      {
        onSuccess: () => setFeedbackComment(""),
      },
    );
  }

  if (contacts.length === 0) {
    return (
      <Card className="p-6">
        <div className="flex items-start gap-3">
          <HeartHandshake className="text-primary mt-0.5 h-5 w-5" aria-hidden />
          <div>
            <h3 className="font-semibold">Add a client first</h3>
            <p className="text-muted-foreground mt-1 text-sm">
              Create a contact, then Novixa can track calls, feedback, deal history, and next-best
              actions for that client.
            </p>
          </div>
        </div>
      </Card>
    );
  }

  const averageRating =
    insights?.averageRating ??
    (recentFeedback.length
      ? recentFeedback.reduce((sum, item) => sum + (item.rating ?? 0), 0) /
        Math.max(1, recentFeedback.filter((item) => item.rating).length)
      : null);

  return (
    <div className="space-y-5">
      <Card className="p-5">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-md flex-1">
            <Label htmlFor="crm-client-select">Selected client</Label>
            <select
              id="crm-client-select"
              className={cn(selectClass, "mt-2")}
              value={selectedContact?.id ?? ""}
              onChange={(event) => setSelectedContactId(event.target.value)}
            >
              {contacts.map((contact) => (
                <option key={contact.id} value={contact.id}>
                  {`${contact.firstName} ${contact.lastName}`.trim()}
                  {contact.companyName ? ` · ${contact.companyName}` : ""}
                </option>
              ))}
            </select>
          </div>
          <div className="text-sm">
            <p className="font-semibold">
              {selectedContact
                ? `${selectedContact.firstName} ${selectedContact.lastName}`.trim()
                : "Client"}
              {selectedCompany ? ` · ${selectedCompany.name}` : ""}
            </p>
            <p className="text-muted-foreground mt-1">
              {selectedContact?.title || "Client contact"}
              {selectedContact?.email ? ` · ${selectedContact.email}` : ""}
              {selectedContact?.phone ? ` · ${selectedContact.phone}` : ""}
            </p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3 xl:grid-cols-5">
          <div className="rounded-xl border p-3">
            <p className="text-muted-foreground text-[11px] font-medium uppercase tracking-wide">
              Health
            </p>
            <p className="mt-1 text-xl font-semibold">
              {insightsLoading ? "…" : `${insights?.healthScore ?? 55}/100`}
            </p>
            <p className="text-muted-foreground text-xs">{insights?.healthLabel ?? "Monitor"}</p>
          </div>
          <div className="rounded-xl border p-3">
            <p className="text-muted-foreground text-[11px] font-medium uppercase tracking-wide">
              Calls logged
            </p>
            <p className="mt-1 text-xl font-semibold">{insights?.callCount ?? recentCalls.length}</p>
            <p className="text-muted-foreground text-xs">
              {insights?.lastContactAt
                ? `Last ${formatRelative(insights.lastContactAt)}`
                : "No call yet"}
            </p>
          </div>
          <div className="rounded-xl border p-3">
            <p className="text-muted-foreground text-[11px] font-medium uppercase tracking-wide">
              Avg. feedback
            </p>
            <p className="mt-1 flex items-center gap-1 text-xl font-semibold">
              <Star className="h-4 w-4 text-amber-500" aria-hidden />
              {averageRating ? averageRating.toFixed(1) : "—"}
            </p>
            <p className="text-muted-foreground text-xs">
              {recentFeedback.length} client replies
            </p>
          </div>
          <div className="rounded-xl border p-3">
            <p className="text-muted-foreground text-[11px] font-medium uppercase tracking-wide">
              Open deals
            </p>
            <p className="mt-1 text-xl font-semibold">
              {insights?.openOpportunityCount ?? contactOpportunities.length}
            </p>
            <p className="text-muted-foreground text-xs">
              {insights?.nextDueAt
                ? `Next due ${formatDate(insights.nextDueAt)}`
                : "No dated next step"}
            </p>
          </div>
          <div className="rounded-xl border p-3">
            <p className="text-muted-foreground text-[11px] font-medium uppercase tracking-wide">
              Overdue
            </p>
            <p className="mt-1 text-xl font-semibold text-destructive">
              {insights?.overdueCount ?? 0}
            </p>
            <p className="text-muted-foreground text-xs">Needs a follow-up</p>
          </div>
        </div>
      </Card>

      <div className="grid gap-5 xl:grid-cols-2">
        <Card className="p-5">
          <h3 className="flex items-center gap-2 font-semibold">
            <PhoneCall className="text-primary h-4 w-4" aria-hidden />
            Log a call
          </h3>
          <p className="text-muted-foreground mt-1 text-sm">
            Capture direction, outcome, duration, and notes against this client.
          </p>
          <form className="mt-4 space-y-3" onSubmit={submitCall}>
            <div>
              <Label htmlFor="call-subject">Subject</Label>
              <Input
                id="call-subject"
                className="mt-1.5"
                value={callSubject}
                onChange={(event) => setCallSubject(event.target.value)}
                required
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <div>
                <Label htmlFor="call-direction">Direction</Label>
                <select
                  id="call-direction"
                  className={cn(selectClass, "mt-1.5")}
                  value={callDirection}
                  onChange={(event) => setCallDirection(event.target.value)}
                >
                  <option value="outbound">Outbound</option>
                  <option value="inbound">Inbound</option>
                  <option value="">Not recorded</option>
                </select>
              </div>
              <div>
                <Label htmlFor="call-outcome">Outcome</Label>
                <select
                  id="call-outcome"
                  className={cn(selectClass, "mt-1.5")}
                  value={callOutcome}
                  onChange={(event) => setCallOutcome(event.target.value)}
                >
                  <option value="interested">Interested</option>
                  <option value="follow-up needed">Follow-up needed</option>
                  <option value="proposal sent">Proposal sent</option>
                  <option value="meeting booked">Meeting booked</option>
                  <option value="not interested">Not interested</option>
                  <option value="voicemail">Voicemail</option>
                </select>
              </div>
              <div>
                <Label htmlFor="call-duration">Minutes</Label>
                <Input
                  id="call-duration"
                  className="mt-1.5"
                  type="number"
                  min={0}
                  value={callDuration}
                  onChange={(event) => setCallDuration(event.target.value)}
                  placeholder="20"
                />
              </div>
            </div>
            <div>
              <Label htmlFor="call-notes">Call notes</Label>
              <Textarea
                id="call-notes"
                className="mt-1.5"
                value={callNotes}
                onChange={(event) => setCallNotes(event.target.value)}
                placeholder="What did the client ask for? What should happen next?"
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <Label htmlFor="call-follow-up">Follow-up due</Label>
                <Input
                  id="call-follow-up"
                  className="mt-1.5"
                  type="datetime-local"
                  value={followUpDue}
                  onChange={(event) => setFollowUpDue(event.target.value)}
                />
              </div>
              <label className="flex items-end gap-2 pb-2 text-sm">
                <input
                  type="checkbox"
                  checked={markCompleted}
                  onChange={(event) => setMarkCompleted(event.target.checked)}
                  className="h-4 w-4"
                />
                Mark call completed now
              </label>
            </div>
            <Button type="submit" disabled={createCall.isPending || !selectedContact}>
              {createCall.isPending ? "Saving…" : "Save call"}
            </Button>
          </form>
        </Card>

        <Card className="p-5">
          <h3 className="flex items-center gap-2 font-semibold">
            <Star className="text-primary h-4 w-4" aria-hidden />
            Record client feedback
          </h3>
          <p className="text-muted-foreground mt-1 text-sm">
            Low ratings automatically become recovery recommendations.
          </p>
          <form className="mt-4 space-y-3" onSubmit={submitFeedback}>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <Label htmlFor="feedback-rating">Rating</Label>
                <select
                  id="feedback-rating"
                  className={cn(selectClass, "mt-1.5")}
                  value={feedbackRating}
                  onChange={(event) => setFeedbackRating(event.target.value)}
                >
                  <option value="5">5 — Excellent</option>
                  <option value="4">4 — Good</option>
                  <option value="3">3 — Okay</option>
                  <option value="2">2 — Poor</option>
                  <option value="1">1 — Very poor</option>
                  <option value="">No rating</option>
                </select>
              </div>
              <div>
                <Label htmlFor="feedback-source">Source</Label>
                <select
                  id="feedback-source"
                  className={cn(selectClass, "mt-1.5")}
                  value={feedbackSource}
                  onChange={(event) => setFeedbackSource(event.target.value)}
                >
                  <option value="call">Call</option>
                  <option value="meeting">Meeting</option>
                  <option value="email">Email</option>
                  <option value="support">Support</option>
                  <option value="survey">Survey</option>
                  <option value="manual">Manual entry</option>
                </select>
              </div>
            </div>
            <div>
              <Label htmlFor="feedback-comment">What did the client say?</Label>
              <Textarea
                id="feedback-comment"
                className="mt-1.5"
                value={feedbackComment}
                onChange={(event) => setFeedbackComment(event.target.value)}
                placeholder="Quote the client or summarise the concern accurately."
                required
              />
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={feedbackFollowUp}
                onChange={(event) => setFeedbackFollowUp(event.target.checked)}
                className="h-4 w-4"
              />
              This feedback needs a follow-up
            </label>
            <Button type="submit" disabled={createFeedback.isPending || !selectedContact}>
              {createFeedback.isPending ? "Saving…" : "Save feedback"}
            </Button>
          </form>
        </Card>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]">
        <Card className="p-5">
          <h3 className="font-semibold">Recent calls & activity</h3>
          <div className="mt-4 space-y-3">
            {recentCalls.length === 0 ? (
              <p className="text-muted-foreground text-sm">No calls logged for this client yet.</p>
            ) : (
              recentCalls.slice(0, 6).map((call) => (
                <div key={call.id} className="rounded-xl border p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-medium">{call.subject}</p>
                    <p className="text-muted-foreground text-xs">
                      {call.completedAt ? formatRelative(call.completedAt) : "Scheduled"}
                    </p>
                  </div>
                  <p className="text-muted-foreground mt-1 text-xs">
                    {[call.direction, call.outcome, call.durationMinutes ? `${call.durationMinutes} min` : ""]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                  {call.notes ? (
                    <p className="mt-2 text-sm leading-relaxed">{call.notes}</p>
                  ) : null}
                </div>
              ))
            )}
          </div>

          <h3 className="mt-6 font-semibold">Feedback history</h3>
          <div className="mt-3 space-y-3">
            {recentFeedback.length === 0 ? (
              <p className="text-muted-foreground text-sm">No feedback recorded yet.</p>
            ) : (
              recentFeedback.slice(0, 5).map((item) => (
                <div key={item.id} className="rounded-xl border p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="flex items-center gap-1 text-sm font-medium">
                      <Star className="h-3.5 w-3.5 text-amber-500" aria-hidden />
                      {item.rating ? `${item.rating}/5` : "No rating"} · {item.source}
                    </p>
                    {item.followUpRequired ? (
                      <span className="bg-destructive/10 text-destructive rounded-full px-2 py-0.5 text-[11px] font-semibold">
                        Follow up
                      </span>
                    ) : null}
                  </div>
                  <p className="mt-1.5 text-sm leading-relaxed">{item.comment}</p>
                </div>
              ))
            )}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="flex items-center gap-2 font-semibold">
            <Lightbulb className="text-primary h-4 w-4" aria-hidden />
            Recommended next actions
          </h3>
          <p className="text-muted-foreground mt-1 text-sm">
            Ranked from overdue work, deal age, call outcomes, and feedback.
          </p>
          <div className="mt-4 space-y-3">
            {visibleRecommendations.length === 0 ? (
              <p className="text-muted-foreground text-sm">
                No urgent recommendation. Log a call or feedback and Novixa will compare it with
                open deals and due dates.
              </p>
            ) : (
              visibleRecommendations.map((item) => (
                <div key={`${item.type}-${item.title}`} className="rounded-xl border bg-accent/40 p-3">
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm font-semibold">{item.title}</p>
                    <span
                      className={cn(
                        "rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize",
                        item.priority === "high"
                          ? "bg-destructive/10 text-destructive"
                          : "bg-primary/10 text-primary",
                      )}
                    >
                      {item.priority} · {item.score}
                    </span>
                  </div>
                  <p className="text-muted-foreground mt-1 text-sm leading-relaxed">{item.reason}</p>
                  {item.dueAt ? (
                    <p className="mt-2 flex items-center gap-1.5 text-xs">
                      <CalendarClock className="h-3.5 w-3.5" aria-hidden /> Due{" "}
                      {formatDate(item.dueAt)}
                    </p>
                  ) : null}
                </div>
              ))
            )}
          </div>

          <h3 className="mt-6 font-semibold">Open deals for this client</h3>
          <div className="mt-3 space-y-2">
            {contactOpportunities.length === 0 ? (
              <p className="text-muted-foreground text-sm">No open deals linked to this client.</p>
            ) : (
              contactOpportunities.slice(0, 5).map((opportunity) => (
                <div
                  key={opportunity.id}
                  className="flex items-center justify-between gap-3 rounded-xl border px-3 py-2 text-sm"
                >
                  <span className="min-w-0 truncate font-medium">{opportunity.title}</span>
                  <span className="text-muted-foreground shrink-0 capitalize">
                    {opportunity.stage.replaceAll("_", " ")}
                  </span>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
