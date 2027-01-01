"use client";

import { useState } from "react";
import { Calendar, Copy, Link2, NotebookPen, Plus, Presentation } from "lucide-react";
import { format } from "date-fns";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { downloadExport } from "@/features/exports/api/export-api";
import { useActiveOrganizationId } from "@/features/organizations/hooks/use-organizations";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  useBookingLinks,
  useCalendarConnections,
  useConnectCalendar,
  useCreateBookingLink,
  useCreateCalendarEvent,
  useCreateMeeting,
  useCreateMeetingActionTasks,
  useGenerateMeetingNotes,
  useMeetings,
  useUpdateMeetingNotes,
  useReminderSettings,
  useUpdateReminders,
} from "@/features/meetings/hooks/use-meetings";
import { useMeetingsStore } from "@/features/meetings/stores/meetings-store";
import type { Meeting, MeetingActionItem, MeetingProvider } from "@/features/meetings/types";
import { toast } from "sonner";

const PROVIDER_LABELS: Record<MeetingProvider, string> = {
  zoom: "Zoom",
  meet: "Google Meet",
  teams: "Microsoft Teams",
  novixa: "Novixa (host in-app)",
};

export function MeetingsWorkspace() {
  const { data: meetings = [], isLoading, isError, refetch } = useMeetings();
  const { data: connections = [] } = useCalendarConnections();
  const { data: bookingLinks = [] } = useBookingLinks();
  const { data: reminders } = useReminderSettings();
  const createMeeting = useCreateMeeting();
  const connectCalendar = useConnectCalendar();
  const createBookingLink = useCreateBookingLink();
  const updateReminders = useUpdateReminders();
  const { createOpen, setCreateOpen } = useMeetingsStore();

  const [title, setTitle] = useState("");
  const [startsAt, setStartsAt] = useState("");
  const [provider, setProvider] = useState<MeetingProvider>("meet");
  const [linkTitle, setLinkTitle] = useState("");
  const [duration, setDuration] = useState(30);
  const organizationId = useActiveOrganizationId();
  const [presentationMeeting, setPresentationMeeting] = useState<Meeting | null>(null);
  const [presentationDetails, setPresentationDetails] = useState("");
  const [exporting, setExporting] = useState(false);
  const createCalendarEvent = useCreateCalendarEvent();
  const updateNotes = useUpdateMeetingNotes();
  const generateNotes = useGenerateMeetingNotes();
  const createActionTasks = useCreateMeetingActionTasks();
  const [notesMeeting, setNotesMeeting] = useState<Meeting | null>(null);
  const [notesAgenda, setNotesAgenda] = useState("");
  const [notesMinutes, setNotesMinutes] = useState("");
  const [notesTranscript, setNotesTranscript] = useState("");
  const [notesItems, setNotesItems] = useState<MeetingActionItem[]>([]);
  const [newItemTitle, setNewItemTitle] = useState("");
  const [newItemDue, setNewItemDue] = useState("");

  function openNotes(meeting: Meeting) {
    setNotesMeeting(meeting);
    setNotesAgenda(meeting.agenda ?? "");
    setNotesMinutes(meeting.minutes ?? "");
    setNotesTranscript("");
    setNotesItems(meeting.actionItems ?? []);
    setNewItemTitle("");
    setNewItemDue("");
  }
  const [calendarMeeting, setCalendarMeeting] = useState<Meeting | null>(null);
  const [calendarStart, setCalendarStart] = useState("");
  const [calendarAttendees, setCalendarAttendees] = useState("");
  const [calendarReminder, setCalendarReminder] = useState("15");

  const upcoming = meetings
    .filter((m) => m.status === "scheduled")
    .sort((a, b) => new Date(a.startsAt).getTime() - new Date(b.startsAt).getTime());

  return (
    <div>
      <PageHeader
        title="Meetings"
        description="Schedule meetings, connect calendars, and share booking links."
        actions={
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden />
            New meeting
          </Button>
        }
      />

      <div className="grid gap-8 lg:grid-cols-[1.4fr_1fr]">
        <section className="space-y-4">
          <h2 className="font-display text-lg font-semibold">Upcoming</h2>
          {isLoading ? (
            <div className="space-y-3" aria-busy="true">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-20 w-full rounded-xl" />
              ))}
            </div>
          ) : null}
          {isError ? (
            <EmptyState
              icon={Calendar}
              title="Couldn’t load meetings"
              description="Check your connection and try again."
              actionLabel="Retry"
              onAction={() => void refetch()}
            />
          ) : null}
          {!isLoading && !isError && upcoming.length === 0 ? (
            <EmptyState
              icon={Calendar}
              title="No upcoming meetings"
              description="Schedule a meeting or share a booking link."
              actionLabel="New meeting"
              onAction={() => setCreateOpen(true)}
            />
          ) : null}
          {!isLoading && upcoming.length > 0 ? (
            <ul className="space-y-3">
              {upcoming.map((meeting) => (
                <li
                  key={meeting.id}
                  className="border-border bg-card flex flex-col gap-2 rounded-xl border p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-medium">{meeting.title}</h3>
                      <Badge variant="secondary">{PROVIDER_LABELS[meeting.provider]}</Badge>
                    </div>
                    <p className="text-muted-foreground mt-1 text-sm">
                      {format(new Date(meeting.startsAt), "PPp")}
                    </p>
                  </div>
                  {meeting.joinUrl ? (
                    <Button variant="outline" size="sm" asChild>
                      <a href={meeting.joinUrl} target="_blank" rel="noreferrer">
                        Join
                      </a>
                    </Button>
                  ) : null}
                  <Button
                    variant="outline"
                    size="sm"
                    className="mt-1 sm:mt-0"
                    onClick={() => openNotes(meeting)}
                  >
                    <NotebookPen className="h-4 w-4" aria-hidden />
                    Notes
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    className="mt-1 sm:mt-0"
                    onClick={() => {
                      setPresentationMeeting(meeting);
                      setPresentationDetails("");
                    }}
                  >
                    <Presentation className="h-4 w-4" aria-hidden />
                    Slides
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    className="mt-1 sm:mt-0"
                    onClick={() => {
                      setCalendarMeeting(meeting);
                      setCalendarStart(format(new Date(meeting.startsAt), "yyyy-MM-dd'T'HH:mm"));
                      setCalendarAttendees("");
                      setCalendarReminder("15");
                    }}
                  >
                    <Calendar className="h-4 w-4" aria-hidden />
                    Calendar
                  </Button>
                </li>
              ))}
            </ul>
          ) : null}
        </section>

        <div className="space-y-8">
          <section className="border-border bg-card space-y-4 rounded-xl border p-5">
            <h2 className="font-display text-lg font-semibold">Calendar connections</h2>
            <div className="space-y-3">
              {(["google", "microsoft"] as const).map((providerKey) => {
                const conn = connections.find((c) => c.provider === providerKey);
                const label = providerKey === "google" ? "Google Calendar" : "Microsoft 365";
                return (
                  <div key={providerKey} className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium">{label}</p>
                      <p className="text-muted-foreground text-xs">
                        {conn?.connected ? (conn.email ?? "Connected") : "Not connected"}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant={conn?.connected ? "secondary" : "outline"}
                      disabled={connectCalendar.isPending || conn?.connected}
                      onClick={() => connectCalendar.mutate(providerKey)}
                    >
                      {conn?.connected ? "Connected" : "Connect"}
                    </Button>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="border-border bg-card space-y-4 rounded-xl border p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold">Booking links</h2>
              <Link2 className="text-muted-foreground h-4 w-4" aria-hidden />
            </div>
            <div className="space-y-3">
              <div className="grid gap-2">
                <Label htmlFor="link-title">Title</Label>
                <Input
                  id="link-title"
                  value={linkTitle}
                  onChange={(e) => setLinkTitle(e.target.value)}
                  placeholder="30-min intro"
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="duration">Duration (minutes)</Label>
                <Input
                  id="duration"
                  type="number"
                  min={15}
                  step={15}
                  value={duration}
                  onChange={(e) => setDuration(Number(e.target.value) || 30)}
                />
              </div>
              <Button
                size="sm"
                disabled={!linkTitle.trim() || createBookingLink.isPending}
                onClick={() => {
                  createBookingLink.mutate(
                    { title: linkTitle.trim(), durationMinutes: duration },
                    { onSuccess: () => setLinkTitle("") },
                  );
                }}
              >
                Create link
              </Button>
            </div>
            <ul className="space-y-2">
              {bookingLinks.map((link) => (
                <li
                  key={link.id}
                  className="border-border flex items-center justify-between gap-2 rounded-lg border px-3 py-2"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{link.title}</p>
                    <p className="text-muted-foreground truncate text-xs">
                      {link.durationMinutes} min · /{link.slug}
                    </p>
                  </div>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label="Copy public link"
                    onClick={async () => {
                      await navigator.clipboard.writeText(link.publicUrl);
                      toast.success("Link copied");
                    }}
                  >
                    <Copy className="h-4 w-4" />
                  </Button>
                </li>
              ))}
            </ul>
          </section>

          <section className="border-border bg-card space-y-4 rounded-xl border p-5">
            <h2 className="font-display text-lg font-semibold">Reminders</h2>
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-medium">Email reminders</p>
                <p className="text-muted-foreground text-xs">Notify attendees before the meeting</p>
              </div>
              <Switch
                checked={reminders?.enabled ?? false}
                disabled={updateReminders.isPending}
                onCheckedChange={(enabled) =>
                  updateReminders.mutate({
                    enabled,
                    minutesBefore: reminders?.minutesBefore ?? 15,
                  })
                }
              />
            </div>
          </section>
        </div>
      </div>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Schedule meeting</DialogTitle>
            <DialogDescription>Create a meeting and generate a join link.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-2">
            <div className="grid gap-2">
              <Label htmlFor="meeting-title">Title</Label>
              <Input
                id="meeting-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Product sync"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="meeting-time">Date & time</Label>
              <Input
                id="meeting-time"
                type="datetime-local"
                value={startsAt}
                onChange={(e) => setStartsAt(e.target.value)}
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="meeting-provider">Provider</Label>
              <Select
                id="meeting-provider"
                value={provider}
                onChange={(e) => setProvider(e.target.value as MeetingProvider)}
              >
                <option value="meet">Google Meet</option>
              </Select>
              <p className="text-muted-foreground mt-1 text-xs">
                Meetings use Google Meet. Connect Google Calendar to create real Meet links.
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button
              disabled={!title.trim() || !startsAt || createMeeting.isPending}
              onClick={() => {
                createMeeting.mutate(
                  {
                    title: title.trim(),
                    startsAt: new Date(startsAt).toISOString(),
                    provider,
                  },
                  {
                    onSuccess: () => {
                      setCreateOpen(false);
                      setTitle("");
                      setStartsAt("");
                      setProvider("meet");
                    },
                  },
                );
              }}
            >
              Create
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(calendarMeeting)}
        onOpenChange={(open) => !open && setCalendarMeeting(null)}
      >
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Add {calendarMeeting?.title} to Google Calendar</DialogTitle>
            <DialogDescription>
              Creates the event with a Google Meet link, email invites, and a reminder.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div className="space-y-2">
              <Label htmlFor="calendar-start">Date and time</Label>
              <Input
                id="calendar-start"
                type="datetime-local"
                value={calendarStart}
                onChange={(event) => setCalendarStart(event.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="calendar-attendees">Invite emails (comma separated)</Label>
              <Input
                id="calendar-attendees"
                value={calendarAttendees}
                onChange={(event) => setCalendarAttendees(event.target.value)}
                placeholder="client@example.com, team@example.com"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="calendar-reminder">Remind me</Label>
              <select
                id="calendar-reminder"
                value={calendarReminder}
                onChange={(event) => setCalendarReminder(event.target.value)}
                className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
              >
                <option value="0">No reminder</option>
                <option value="5">5 minutes before</option>
                <option value="10">10 minutes before</option>
                <option value="15">15 minutes before</option>
                <option value="30">30 minutes before</option>
                <option value="60">1 hour before</option>
              </select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCalendarMeeting(null)}>
              Cancel
            </Button>
            <Button
              disabled={!calendarStart || createCalendarEvent.isPending}
              onClick={() => {
                if (!calendarMeeting) return;
                createCalendarEvent.mutate(
                  {
                    title: calendarMeeting.title,
                    startsAt: new Date(calendarStart).toISOString(),
                    attendees: calendarAttendees
                      .split(",")
                      .map((item) => item.trim())
                      .filter(Boolean),
                    reminderMinutes: Number(calendarReminder),
                    meetingId: calendarMeeting.id,
                  },
                  { onSuccess: () => setCalendarMeeting(null) },
                );
              }}
            >
              {createCalendarEvent.isPending ? "Adding…" : "Add to calendar"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={Boolean(presentationMeeting)}
        onOpenChange={(open) => !open && setPresentationMeeting(null)}
      >
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Presentation for {presentationMeeting?.title}</DialogTitle>
            <DialogDescription>
              Describe what the presentation should cover. Novixa builds the PowerPoint deck and you
              can download it immediately.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div className="border-border bg-muted/40 rounded-lg border p-3 text-sm">
              <p className="font-medium">{presentationMeeting?.title}</p>
              <p className="text-muted-foreground text-xs">
                {presentationMeeting ? format(new Date(presentationMeeting.startsAt), "PPp") : ""}
              </p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="presentation-details">What should the deck include?</Label>
              <Textarea
                id="presentation-details"
                rows={6}
                value={presentationDetails}
                onChange={(event) => setPresentationDetails(event.target.value)}
                placeholder={
                  "Agenda\nProgress since last meeting\nDecisions needed\nNext steps and owners"
                }
              />
              <p className="text-muted-foreground text-xs">
                One idea per line. Each heading or group of lines becomes a slide.
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPresentationMeeting(null)}>
              Cancel
            </Button>
            <Button
              disabled={!presentationDetails.trim() || exporting || !organizationId}
              onClick={async () => {
                if (!presentationMeeting || !organizationId) return;
                setExporting(true);
                try {
                  const lines = presentationDetails
                    .split("\n")
                    .map((line) => line.trim())
                    .filter(Boolean);
                  const slides = [
                    {
                      title: presentationMeeting.title,
                      bullets: [
                        format(new Date(presentationMeeting.startsAt), "PPp"),
                        `Provider: ${PROVIDER_LABELS[presentationMeeting.provider]}`,
                        presentationMeeting.joinUrl
                          ? `Join: ${presentationMeeting.joinUrl}`
                          : "Join link pending",
                      ],
                    },
                  ];
                  for (let index = 0; index < lines.length; index += 6) {
                    slides.push({
                      title: lines[index].slice(0, 80),
                      bullets: lines.slice(index + 1, index + 6),
                    });
                  }
                  await downloadExport(
                    {
                      title: presentationMeeting.title,
                      content: presentationDetails,
                      format: "pptx",
                      slides,
                    },
                    organizationId,
                  );
                  toast.success("PowerPoint downloaded");
                  setPresentationMeeting(null);
                } catch (error) {
                  toast.error(error instanceof Error ? error.message : "Export failed");
                } finally {
                  setExporting(false);
                }
              }}
            >
              {exporting ? "Building deck…" : "Generate PowerPoint"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog
        open={notesMeeting !== null}
        onOpenChange={(open) => {
          if (!open) setNotesMeeting(null);
        }}
      >
        <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Notes for {notesMeeting?.title}</DialogTitle>
            <DialogDescription>
              AI drafts agendas and minutes from meeting context and the transcript you paste.
              Nothing is sent or assigned until you create tasks below.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-5 py-2">
            <section className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="notes-agenda">Agenda</Label>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={generateNotes.isPending || !notesMeeting}
                  onClick={() =>
                    notesMeeting &&
                    generateNotes.mutate(
                      { meetingId: notesMeeting.id, kind: "agenda" },
                      { onSuccess: (updated) => setNotesAgenda(updated.agenda ?? "") },
                    )
                  }
                >
                  {generateNotes.isPending ? "Drafting…" : "Generate with AI"}
                </Button>
              </div>
              <Textarea
                id="notes-agenda"
                rows={5}
                value={notesAgenda}
                onChange={(e) => setNotesAgenda(e.target.value)}
                placeholder="Objectives, discussion points, decisions needed…"
              />
            </section>

            <section className="space-y-2">
              <Label htmlFor="notes-transcript">Transcript (for minutes)</Label>
              <Textarea
                id="notes-transcript"
                rows={4}
                value={notesTranscript}
                onChange={(e) => setNotesTranscript(e.target.value)}
                placeholder="Paste the meeting transcript here. Only do this with participant consent."
              />
              <p className="text-muted-foreground text-xs">
                Recording/transcription must respect participant consent and org policy.
              </p>
            </section>

            <section className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="notes-minutes">Minutes</Label>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={generateNotes.isPending || !notesMeeting || !notesTranscript.trim()}
                  onClick={() =>
                    notesMeeting &&
                    generateNotes.mutate(
                      { meetingId: notesMeeting.id, kind: "minutes", transcript: notesTranscript },
                      {
                        onSuccess: (updated) => {
                          setNotesMinutes(updated.minutes ?? "");
                          setNotesItems(updated.actionItems ?? []);
                        },
                      },
                    )
                  }
                >
                  Generate minutes + action items
                </Button>
              </div>
              <Textarea
                id="notes-minutes"
                rows={6}
                value={notesMinutes}
                onChange={(e) => setNotesMinutes(e.target.value)}
                placeholder="Decisions made, key discussion points…"
              />
            </section>

            <section className="space-y-2">
              <Label>Action items</Label>
              {notesItems.length === 0 ? (
                <p className="text-muted-foreground text-sm">
                  No action items yet — generate minutes or add one below.
                </p>
              ) : (
                <ul className="space-y-1.5">
                  {notesItems.map((item, index) => (
                    <li
                      key={`${item.title}-${index}`}
                      className="border-border flex items-center gap-2 rounded-lg border px-3 py-2 text-sm"
                    >
                      <input
                        type="checkbox"
                        checked={item.done}
                        onChange={(e) =>
                          setNotesItems((prev) =>
                            prev.map((it, i) =>
                              i === index ? { ...it, done: e.target.checked } : it,
                            ),
                          )
                        }
                        aria-label={`Mark ${item.title} done`}
                      />
                      <span className={item.done ? "line-through opacity-60" : "flex-1"}>
                        {item.title}
                      </span>
                      {item.dueDate ? (
                        <span className="text-muted-foreground text-xs">Due {item.dueDate}</span>
                      ) : null}
                      {item.taskId ? <Badge variant="secondary">Task created</Badge> : null}
                      {!item.taskId && !item.done ? (
                        <span className="text-muted-foreground text-xs">No task yet</span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
              <div className="flex flex-wrap gap-2">
                <Input
                  value={newItemTitle}
                  onChange={(e) => setNewItemTitle(e.target.value)}
                  placeholder="New action item…"
                  className="min-w-[200px] flex-1"
                  aria-label="New action item title"
                />
                <Input
                  type="date"
                  value={newItemDue}
                  onChange={(e) => setNewItemDue(e.target.value)}
                  aria-label="New action item due date"
                  className="w-40"
                />
                <Button
                  type="button"
                  variant="outline"
                  disabled={!newItemTitle.trim()}
                  onClick={() => {
                    setNotesItems((prev) => [
                      ...prev,
                      {
                        title: newItemTitle.trim(),
                        assigneeId: null,
                        dueDate: newItemDue || null,
                        done: false,
                        taskId: null,
                      },
                    ]);
                    setNewItemTitle("");
                    setNewItemDue("");
                  }}
                >
                  Add
                </Button>
              </div>
            </section>
          </div>

          <DialogFooter className="flex-wrap gap-2">
            <Button
              variant="outline"
              disabled={createActionTasks.isPending || !notesMeeting}
              onClick={() =>
                notesMeeting &&
                createActionTasks.mutate(notesMeeting.id, {
                  onSuccess: (result) => setNotesItems(result.actionItems),
                })
              }
            >
              Create tasks from action items
            </Button>
            <Button variant="ghost" onClick={() => setNotesMeeting(null)}>
              Close
            </Button>
            <Button
              disabled={updateNotes.isPending || !notesMeeting}
              onClick={() =>
                notesMeeting &&
                updateNotes.mutate(
                  {
                    meetingId: notesMeeting.id,
                    agenda: notesAgenda,
                    minutes: notesMinutes,
                    actionItems: notesItems,
                  },
                  { onSuccess: () => setNotesMeeting(null) },
                )
              }
            >
              {updateNotes.isPending ? "Saving…" : "Save notes"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
