export type MeetingProvider = "zoom" | "meet" | "teams" | "novixa";

export type MeetingStatus = "scheduled" | "completed" | "cancelled";

export type MeetingActionItem = {
  title: string;
  assigneeId: string | null;
  dueDate: string | null;
  done: boolean;
  taskId: string | null;
};

export type Meeting = {
  id: string;
  title: string;
  startsAt: string;
  endsAt?: string | null;
  provider: MeetingProvider;
  joinUrl?: string | null;
  status: MeetingStatus;
  agenda?: string;
  minutes?: string;
  actionItems?: MeetingActionItem[];
  createdAt: string;
  updatedAt: string;
};

export type CalendarProvider = "google" | "microsoft";

export type CalendarConnection = {
  id: string;
  provider: CalendarProvider;
  email?: string;
  connected: boolean;
  connectedAt?: string | null;
  oauthUrl?: string;
};

export type BookingLink = {
  id: string;
  title: string;
  slug: string;
  durationMinutes: number;
  publicUrl: string;
  enabled: boolean;
  createdAt: string;
};

export type ReminderSettings = {
  enabled: boolean;
  minutesBefore: number;
};

export type CreateMeetingInput = {
  title: string;
  startsAt: string;
  endsAt?: string;
  durationMinutes?: number;
  description?: string;
  provider: MeetingProvider;
};

export type CreateBookingLinkInput = {
  title: string;
  durationMinutes: number;
  slug?: string;
};

export type CreateCalendarEventInput = {
  title: string;
  startsAt: string;
  endsAt?: string;
  description?: string;
  attendees?: string[];
  reminderMinutes?: number;
  meetingId?: string;
};

export type CalendarEventResult = {
  eventId: string;
  htmlLink: string;
  meetLink: string;
  start: string;
  end: string;
};
