"""Meetings application services."""

from __future__ import annotations

from datetime import timedelta
from urllib.parse import urlencode
from uuid import UUID, uuid4

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.meetings.application.dto import (
    BookingDTO,
    BookingLinkDTO,
    CalendarConnectionDTO,
    MeetingDTO,
    ReminderDTO,
)
from apps.meetings.domain.entities import CalendarProvider
from apps.meetings.domain.exceptions import (
    BookingLinkNotFoundError,
    CalendarConnectionNotFoundError,
    InvalidCalendarProviderError,
    MeetingNotFoundError,
    ReminderNotFoundError,
)
from apps.meetings.infrastructure.models import (
    Booking,
    BookingLink,
    CalendarConnection,
    Meeting,
    MeetingReminder,
)
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from infrastructure.security.crypto import encrypt_value


class MeetingService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    # Meetings CRUD
    def list_meetings(self, actor_id: UUID, organization_id: UUID) -> list[MeetingDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._meeting_dto(m) for m in Meeting.objects.filter(organization_id=organization_id)
        ]

    def create_meeting(self, actor_id: UUID, organization_id: UUID, data: dict) -> MeetingDTO:
        self._require_member(actor_id, organization_id)
        if not data.get("timezone"):
            # Default to the organization's configured timezone.
            from apps.organizations.infrastructure.models import Organization

            org = Organization.objects.filter(pk=organization_id).first()
            if org is not None and org.timezone:
                data = {**data, "timezone": org.timezone}
        starts_at = data["starts_at"]
        ends_at = data.get("ends_at") or (starts_at + timedelta(hours=1))
        provider = data.get("provider", Meeting.Provider.OTHER)
        if provider in {"meet", "google"}:
            provider = Meeting.Provider.GOOGLE_MEET
        elif provider == "novixa":
            provider = Meeting.Provider.OTHER
        meeting = Meeting.objects.create(
            organization_id=organization_id,
            title=data["title"],
            description=data.get("description", ""),
            starts_at=starts_at,
            ends_at=ends_at,
            timezone=data.get("timezone", "UTC"),
            location=data.get("location", ""),
            meeting_url=data.get("meeting_url", ""),
            provider=provider,
            status=data.get("status", Meeting.Status.SCHEDULED),
            organizer_id=data.get("organizer_id") or actor_id,
            attendees=data.get("attendees") or [],
        )
        return self._meeting_dto(meeting)

    def get_meeting(self, actor_id: UUID, meeting_id: UUID) -> MeetingDTO:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        return self._meeting_dto(meeting)

    def update_meeting(self, actor_id: UUID, meeting_id: UUID, data: dict) -> MeetingDTO:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        for key in (
            "title",
            "description",
            "starts_at",
            "ends_at",
            "timezone",
            "location",
            "meeting_url",
            "provider",
            "status",
            "organizer_id",
            "attendees",
            "agenda",
            "minutes",
        ):
            if key in data:
                setattr(meeting, key, data[key])
        if "action_items" in data and data["action_items"] is not None:
            meeting.action_items = self._clean_action_items(data["action_items"])
        meeting.save()
        return self._meeting_dto(meeting)

    def delete_meeting(self, actor_id: UUID, meeting_id: UUID) -> None:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        meeting.delete()

    @staticmethod
    def _clean_action_items(raw) -> list[dict]:
        if not isinstance(raw, list):
            from apps.core.domain.exceptions import ValidationError

            raise ValidationError("action_items must be a list.")
        cleaned: list[dict] = []
        for item in raw[:50]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()[:255]
            if not title:
                continue
            assignee_id = item.get("assignee_id") or None
            if assignee_id is not None:
                try:
                    assignee_id = str(UUID(str(assignee_id)))
                except (TypeError, ValueError):
                    assignee_id = None
            due = item.get("due_date") or None
            if due is not None:
                from django.utils.dateparse import parse_date

                parsed = parse_date(str(due)[:10])
                due = parsed.isoformat() if parsed else None
            task_id = item.get("task_id") or None
            if task_id is not None:
                try:
                    task_id = str(UUID(str(task_id)))
                except (TypeError, ValueError):
                    task_id = None
            cleaned.append(
                {
                    "title": title,
                    "assignee_id": assignee_id,
                    "due_date": due,
                    "done": bool(item.get("done")),
                    "task_id": task_id,
                }
            )
        return cleaned

    def generate_notes(
        self, actor_id: UUID, meeting_id: UUID, kind: str, transcript: str = ""
    ) -> MeetingDTO:
        """AI-draft agenda or minutes (minutes from a supplied transcript).

        Results are saved as editable drafts on the meeting — nothing is
        published or assigned anywhere else. Recording/transcription must
        respect participant consent (spec §17); transcripts are supplied
        by the organizer explicitly.
        """
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        kind = (kind or "").strip().lower()
        if kind not in {"agenda", "minutes"}:
            from apps.core.domain.exceptions import ValidationError

            raise ValidationError("kind must be agenda or minutes.")
        if kind == "minutes" and not (transcript or "").strip():
            from apps.core.domain.exceptions import ValidationError

            raise ValidationError("Paste the meeting transcript to generate minutes.")
        from infrastructure.ai.llm import complete
        from infrastructure.ai.quota import evaluate_token_quota, record_ai_usage

        quota = evaluate_token_quota(meeting.organization_id)
        if not quota.allowed:
            from apps.core.domain.exceptions import ValidationError

            raise ValidationError("AI usage limit reached for this workspace.")
        attendees_text = ", ".join(
            str(a.get("name") or a.get("email") or "") if isinstance(a, dict) else str(a)
            for a in (meeting.attendees or [])
        )
        context = (
            f"Meeting: {meeting.title}\n"
            f"When: {meeting.starts_at.isoformat()} ({meeting.timezone})\n"
            f"Attendees: {attendees_text or 'Not listed'}\n"
            f"Description: {meeting.description or 'None'}\n"
            f"Existing agenda: {meeting.agenda or 'None'}"
        )
        if kind == "agenda":
            prompt = (
                "Prepare a concise meeting agenda in markdown with sections: Objectives, "
                "Discussion points, Decisions needed, Action items to confirm. Use only the "
                "context below; do not invent attendees or facts.\n\n" + context
            )
            text = complete(
                prompt,
                system="You are an executive assistant preparing meeting materials.",
                organization_id=str(meeting.organization_id),
            )
            meeting.agenda = text.strip()
            meeting.save(update_fields=["agenda", "updated_at"])
        else:
            prompt = (
                "From the transcript below, produce ONLY a JSON object (no prose outside it): "
                '{"minutes": "markdown summary with decisions made", '
                '"action_items": [{"title": "...", "due_date": "YYYY-MM-DD or null"}]}. '
                "Include every commitment as an action item. Do not invent decisions.\n\n"
                f"Context:\n{context}\n\nTranscript:\n{(transcript or '')[:12000]}"
            )
            raw_text = complete(
                prompt,
                system="You extract faithful meeting minutes and action items.",
                organization_id=str(meeting.organization_id),
            )
            import json

            parsed = None
            cleaned_text = raw_text.strip()
            if cleaned_text.startswith("```"):
                cleaned_text = cleaned_text.strip("`").strip()
                if cleaned_text.lower().startswith("json"):
                    cleaned_text = cleaned_text[4:].strip()
            try:
                parsed = json.loads(cleaned_text)
            except (ValueError, TypeError):
                parsed = None
            if isinstance(parsed, dict) and isinstance(parsed.get("minutes"), str):
                meeting.minutes = parsed["minutes"].strip()
                meeting.action_items = self._clean_action_items(parsed.get("action_items") or [])
            else:
                meeting.minutes = raw_text.strip()
                meeting.action_items = []
            meeting.save(update_fields=["minutes", "action_items", "updated_at"])
        record_ai_usage(
            meeting.organization_id,
            tokens=200,
            feature=f"meeting:{kind}",
        )
        return self._meeting_dto(meeting)

    @transaction.atomic
    def create_action_item_tasks(self, actor_id: UUID, meeting_id: UUID) -> dict:
        """Turn open action items into Project tasks (idempotent per item)."""
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        from django.utils.dateparse import parse_date

        from apps.projects.infrastructure.models import Project, ProjectTask

        items = self._clean_action_items(meeting.action_items or [])
        project = (
            Project.objects.filter(organization_id=meeting.organization_id)
            .order_by("created_at")
            .first()
        )
        if project is None:
            project = Project.objects.create(
                organization_id=meeting.organization_id,
                name="Meeting follow-ups",
                description="Default project for meeting action items.",
                owner_id=actor_id,
                created_by_id=actor_id,
            )
        created = 0
        for item in items:
            if item.get("task_id") or item.get("done"):
                continue
            assignee_id = item.get("assignee_id")
            if (
                assignee_id
                and self._memberships.get(UUID(assignee_id), meeting.organization_id) is None
            ):
                assignee_id = None
            task = ProjectTask.objects.create(
                organization_id=meeting.organization_id,
                project=project,
                title=item["title"][:255],
                description=f"Action item from meeting “{meeting.title}”.",
                priority="normal",
                due_date=parse_date(item["due_date"]) if item.get("due_date") else None,
                assignee_id=assignee_id,
                created_by_id=actor_id,
            )
            item["task_id"] = str(task.id)
            created += 1
        meeting.action_items = items
        meeting.save(update_fields=["action_items", "updated_at"])
        return {"created": created, "action_items": items, "meeting_id": str(meeting.id)}

    def create_meeting_link(self, actor_id: UUID, meeting_id: UUID) -> MeetingDTO:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        if meeting.provider == Meeting.Provider.GOOGLE_MEET:
            from apps.core.domain.exceptions import ValidationError
            from apps.meetings.infrastructure.models import CalendarConnection

            connected = CalendarConnection.objects.filter(
                organization_id=meeting.organization_id,
                provider="google",
                status=CalendarConnection.Status.ACTIVE,
            ).exists()
            if not connected:
                raise ValidationError("Connect Google Calendar first to create a Google Meet link.")
            result = self.create_calendar_event(
                actor_id,
                meeting.organization_id,
                {
                    "title": meeting.title,
                    "starts_at": meeting.starts_at,
                    "ends_at": meeting.ends_at,
                    "description": meeting.description,
                    "meeting_id": meeting.id,
                },
            )
            if result.get("meet_link"):
                meeting.meeting_url = result["meet_link"]
                meeting.save(update_fields=["meeting_url", "updated_at"])
            return self._meeting_dto(meeting)

        stub_id = uuid4().hex[:10]
        urls = {
            Meeting.Provider.ZOOM: f"https://zoom.us/j/stub-{stub_id}",
            Meeting.Provider.TEAMS: f"https://teams.microsoft.com/l/meetup-join/stub-{stub_id}",
            Meeting.Provider.IN_PERSON: "",
            Meeting.Provider.OTHER: f"https://novixa.ai/meet/stub-{stub_id}",
        }
        meeting.meeting_url = urls.get(meeting.provider, urls[Meeting.Provider.OTHER])
        meeting.save(update_fields=["meeting_url", "updated_at"])
        return self._meeting_dto(meeting)

    # Calendar connections
    def list_calendar_connections(
        self, actor_id: UUID, organization_id: UUID
    ) -> list[CalendarConnectionDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._connection_dto(c)
            for c in CalendarConnection.objects.filter(organization_id=organization_id)
        ]

    def create_calendar_connection(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> CalendarConnectionDTO:
        self._require_member(actor_id, organization_id)
        conn = CalendarConnection.objects.create(
            organization_id=organization_id,
            user_id=data.get("user_id") or actor_id,
            provider=data["provider"],
            status=data.get("status", CalendarConnection.Status.PENDING),
            access_token=encrypt_value(data.get("access_token", "")),
            refresh_token=encrypt_value(data.get("refresh_token", "")),
            metadata=data.get("metadata") or {},
            expires_at=data.get("expires_at"),
        )
        return self._connection_dto(conn)

    def connect_calendar(self, actor_id: UUID, organization_id: UUID, provider: str) -> dict:
        self._require_member(actor_id, organization_id)
        if provider not in {p.value for p in CalendarProvider}:
            raise InvalidCalendarProviderError()
        frontend = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
        client_id = (
            getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "")
            if provider == "google"
            else getattr(settings, "MICROSOFT_CLIENT_ID", "")
        )
        if not client_id:
            # Never send users to a provider with a fake client id.
            return {
                "provider": provider,
                "oauth_url": "",
                "stub": True,
                "message": (
                    "Calendar sign-in is not configured yet. Add the OAuth client ID "
                    "and secret on the API."
                ),
            }
        scope = (
            "openid email "
            "https://www.googleapis.com/auth/calendar.events "
            "https://www.googleapis.com/auth/calendar.readonly"
            if provider == "google"
            else "offline_access Calendars.ReadWrite"
        )
        authorize_url = (
            "https://accounts.google.com/o/oauth2/v2/auth"
            if provider == "google"
            else "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        )
        params = {
            "client_id": client_id,
            "redirect_uri": f"{frontend}/calendar/callback",
            "response_type": "code",
            "scope": scope,
            "state": f"{organization_id}:{actor_id}:{provider}",
        }
        if provider == "google":
            params.update(
                {
                    "access_type": "offline",
                    "prompt": "consent",
                    "include_granted_scopes": "true",
                }
            )
        query = urlencode(params)
        return {
            "provider": provider,
            "oauth_url": f"{authorize_url}?{query}",
            "stub": False,
        }

    def calendar_callback(self, actor_id: UUID, data: dict) -> CalendarConnectionDTO:
        import httpx
        from django.conf import settings

        from apps.core.domain.exceptions import ServiceUnavailableError, ValidationError

        organization_id = data["organization_id"]
        self._require_member(actor_id, organization_id)
        provider = data.get("provider", CalendarProvider.GOOGLE.value)
        if provider not in {p.value for p in CalendarProvider}:
            raise InvalidCalendarProviderError()
        code = (data.get("code") or "").strip()
        frontend = (getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000").rstrip("/")
        if provider == "google":
            client_id = getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "")
            client_secret = getattr(settings, "GOOGLE_CALENDAR_CLIENT_SECRET", "")
            token_url = "https://oauth2.googleapis.com/token"
            payload = {
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": f"{frontend}/calendar/callback",
                "grant_type": "authorization_code",
            }
        else:
            client_id = getattr(settings, "MICROSOFT_CLIENT_ID", "")
            client_secret = getattr(settings, "MICROSOFT_CLIENT_SECRET", "")
            token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
            payload = {
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": f"{frontend}/calendar/callback",
                "grant_type": "authorization_code",
                "scope": "Calendars.ReadWrite offline_access",
            }
        if not code:
            raise ValidationError("Google/Microsoft returned no authorization code.")
        if not client_id or not client_secret:
            raise ServiceUnavailableError(
                "Calendar sign-in is not configured. Add the OAuth client ID and secret on the API."
            )
        try:
            response = httpx.post(token_url, data=payload, timeout=20)
            response.raise_for_status()
            tokens = response.json()
        except Exception as exc:
            raise ServiceUnavailableError(
                "Calendar authorization could not be completed. Try connecting again."
            ) from exc
        access_token = str(tokens.get("access_token") or "")
        if not access_token:
            raise ServiceUnavailableError("The calendar provider returned no access token.")
        expires_in = int(tokens.get("expires_in") or 3600)
        conn = CalendarConnection.objects.create(
            organization_id=organization_id,
            user_id=actor_id,
            provider=provider,
            status=CalendarConnection.Status.ACTIVE,
            access_token=encrypt_value(access_token),
            refresh_token=encrypt_value(str(tokens.get("refresh_token") or "")),
            metadata={
                "stub": False,
                "scope": str(tokens.get("scope") or ""),
                "token_type": str(tokens.get("token_type") or ""),
            },
            expires_at=timezone.now() + timedelta(seconds=expires_in),
        )
        return self._connection_dto(conn)

    def create_calendar_event(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        """Create a Google Calendar event with a Meet link and reminders."""
        import httpx

        from apps.core.domain.exceptions import ValidationError
        from apps.meetings.infrastructure.models import CalendarConnection

        self._require_member(actor_id, organization_id)
        conn = (
            CalendarConnection.objects.filter(
                organization_id=organization_id,
                provider="google",
                status=CalendarConnection.Status.ACTIVE,
            )
            .order_by("-created_at")
            .first()
        )
        if conn is None:
            raise ValidationError("Connect Google Calendar first (Meetings → Calendar).")
        access_token = self._google_access_token(conn)
        if not access_token:
            raise ValidationError("Google Calendar needs to be reconnected.")

        start = data["starts_at"]
        end = data.get("ends_at") or (start + timedelta(minutes=30))
        reminder = int(data.get("reminder_minutes", 15) or 0)
        payload = {
            "summary": data["title"],
            "description": data.get("description", ""),
            "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
            "conferenceData": {
                "createRequest": {
                    "requestId": uuid4().hex,
                    "conferenceSolutionKey": {"type": "hangoutsMeet"},
                }
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "popup", "minutes": reminder},
                    {"method": "email", "minutes": reminder},
                ]
                if reminder
                else [],
            },
        }
        attendees = [email for email in data.get("attendees", []) if email]
        if attendees:
            payload["attendees"] = [{"email": email} for email in attendees]
        try:
            response = httpx.post(
                "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                params={"conferenceDataVersion": 1, "sendUpdates": "all"},
                headers={"Authorization": f"Bearer {access_token}"},
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            event = response.json()
        except Exception as exc:
            raise ValidationError(
                "Google Calendar could not create the event. Reconnect and try again."
            ) from exc

        meet_link = str(event.get("hangoutLink") or "")
        if not meet_link:
            for entry in (event.get("conferenceData") or {}).get("entryPoints") or []:
                if entry.get("entryPointType") == "video" and entry.get("uri"):
                    meet_link = str(entry["uri"])
                    break
        meeting_id = data.get("meeting_id")
        if meeting_id:
            from apps.meetings.infrastructure.models import Meeting

            updates = {"updated_at": timezone.now()}
            if meet_link:
                updates["meeting_url"] = meet_link
            Meeting.objects.filter(id=meeting_id, organization_id=organization_id).update(**updates)
        return {
            "event_id": str(event.get("id") or ""),
            "html_link": str(event.get("htmlLink") or ""),
            "meet_link": meet_link,
            "start": str((event.get("start") or {}).get("dateTime") or start.isoformat()),
            "end": str((event.get("end") or {}).get("dateTime") or end.isoformat()),
        }

    @staticmethod
    def _google_access_token(conn) -> str:
        """Return a valid Google access token, refreshing and persisting if needed."""
        import httpx
        from django.conf import settings

        from infrastructure.security.crypto import decrypt_value, encrypt_value

        token = decrypt_value(conn.access_token)
        expires_at = conn.expires_at
        if token and (expires_at is None or expires_at > timezone.now() + timedelta(minutes=2)):
            return token
        refresh = decrypt_value(conn.refresh_token)
        client_id = getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "")
        client_secret = getattr(settings, "GOOGLE_CALENDAR_CLIENT_SECRET", "")
        if not (refresh and client_id and client_secret):
            return token
        try:
            response = httpx.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": refresh,
                    "grant_type": "refresh_token",
                },
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return token
        new_token = str(payload.get("access_token") or "")
        if not new_token:
            return token
        conn.access_token = encrypt_value(new_token)
        conn.expires_at = timezone.now() + timedelta(seconds=int(payload.get("expires_in") or 3600))
        conn.save(update_fields=["access_token", "expires_at", "updated_at"])
        return new_token

    # Booking links
    def list_booking_links(self, actor_id: UUID, organization_id: UUID) -> list[BookingLinkDTO]:
        self._require_member(actor_id, organization_id)
        return [
            self._booking_link_dto(b)
            for b in BookingLink.objects.filter(organization_id=organization_id)
        ]

    def create_booking_link(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> BookingLinkDTO:
        self._require_member(actor_id, organization_id)
        slug = data.get("slug") or slugify(f"{actor_id.hex[:8]}-{uuid4().hex[:6]}")
        link = BookingLink.objects.create(
            organization_id=organization_id,
            user_id=data.get("user_id") or actor_id,
            slug=slug,
            duration_minutes=data.get("duration_minutes", 30),
            buffer_minutes=data.get("buffer_minutes", 0),
            availability=data.get("availability") or {},
            is_active=data.get("is_active", True),
        )
        return self._booking_link_dto(link)

    def get_booking_link(self, actor_id: UUID, link_id: UUID) -> BookingLinkDTO:
        link = self._get_booking_link(link_id)
        self._require_member(actor_id, link.organization_id)
        return self._booking_link_dto(link)

    def update_booking_link(self, actor_id: UUID, link_id: UUID, data: dict) -> BookingLinkDTO:
        link = self._get_booking_link(link_id)
        self._require_member(actor_id, link.organization_id)
        for key in (
            "slug",
            "duration_minutes",
            "buffer_minutes",
            "availability",
            "is_active",
        ):
            if key in data:
                setattr(link, key, data[key])
        link.save()
        return self._booking_link_dto(link)

    def delete_booking_link(self, actor_id: UUID, link_id: UUID) -> None:
        link = self._get_booking_link(link_id)
        self._require_member(actor_id, link.organization_id)
        link.delete()

    def get_public_booking_link(self, slug: str) -> BookingLinkDTO:
        try:
            link = BookingLink.objects.get(slug=slug, is_active=True)
        except BookingLink.DoesNotExist as exc:
            raise BookingLinkNotFoundError() from exc
        return self._booking_link_dto(link)

    def book_public(self, slug: str, data: dict) -> BookingDTO:
        try:
            link = BookingLink.objects.get(slug=slug, is_active=True)
        except BookingLink.DoesNotExist as exc:
            raise BookingLinkNotFoundError() from exc
        starts_at = data["starts_at"]
        ends_at = data.get("ends_at") or (starts_at + timedelta(minutes=link.duration_minutes))
        meeting = Meeting.objects.create(
            organization_id=link.organization_id,
            title=f"Booking with {data['invitee_name']}",
            description=f"Booked via /{link.slug}",
            starts_at=starts_at,
            ends_at=ends_at,
            timezone=data.get("timezone", "UTC"),
            provider=Meeting.Provider.OTHER,
            status=Meeting.Status.SCHEDULED,
            organizer_id=link.user_id,
            attendees=[{"name": data["invitee_name"], "email": data["invitee_email"]}],
        )
        booking = Booking.objects.create(
            booking_link=link,
            invitee_name=data["invitee_name"],
            invitee_email=data["invitee_email"],
            starts_at=starts_at,
            ends_at=ends_at,
            status=Booking.Status.CONFIRMED,
            meeting=meeting,
        )
        return self._booking_dto(booking)

    # Reminders
    def list_reminders(self, actor_id: UUID, meeting_id: UUID) -> list[ReminderDTO]:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        return [self._reminder_dto(r) for r in MeetingReminder.objects.filter(meeting=meeting)]

    def create_reminder(self, actor_id: UUID, meeting_id: UUID, data: dict) -> ReminderDTO:
        meeting = self._get_meeting(meeting_id)
        self._require_member(actor_id, meeting.organization_id)
        reminder = MeetingReminder.objects.create(
            meeting=meeting,
            remind_at=data["remind_at"],
            channel=data.get("channel", MeetingReminder.Channel.EMAIL),
        )
        return self._reminder_dto(reminder)

    def send_due_reminders(self) -> int:
        """Deliver due meeting reminders as in-app notifications (plus email
        for email-channel reminders). Called by the scheduler endpoint."""
        from django.core.mail import send_mail

        from apps.accounts.infrastructure.models import User
        from apps.dashboard.infrastructure.models import Notification

        now = timezone.now()
        due = MeetingReminder.objects.filter(
            sent_at__isnull=True, remind_at__lte=now
        ).select_related("meeting")
        count = 0
        for reminder in due:
            reminder.sent_at = now
            reminder.save(update_fields=["sent_at", "updated_at"])
            meeting = reminder.meeting
            if meeting.status == Meeting.Status.CANCELLED:
                continue

            starts = meeting.starts_at.strftime("%b %d, %Y %H:%M UTC")
            title = f"Meeting reminder: {meeting.title}"
            body = f"{meeting.title} starts {starts}."
            if meeting.meeting_url:
                body += f" Join: {meeting.meeting_url}"

            if meeting.organizer_id:
                Notification.objects.create(
                    user_id=meeting.organizer_id,
                    organization_id=meeting.organization_id,
                    title=title,
                    body=body,
                    type=Notification.Type.INFO,
                    link="/meetings",
                )
                if reminder.channel == MeetingReminder.Channel.EMAIL:
                    email = (
                        User.objects.filter(pk=meeting.organizer_id)
                        .values_list("email", flat=True)
                        .first()
                    )
                    if email:
                        send_mail(
                            title,
                            body,
                            settings.DEFAULT_FROM_EMAIL,
                            [email],
                            fail_silently=True,
                        )
            count += 1
        return count

    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        if self._memberships.get(user_id, organization_id) is None:
            raise NotOrganizationMemberError()

    def _get_meeting(self, meeting_id: UUID) -> Meeting:
        try:
            return Meeting.objects.get(pk=meeting_id)
        except Meeting.DoesNotExist as exc:
            raise MeetingNotFoundError() from exc

    def _get_booking_link(self, link_id: UUID) -> BookingLink:
        try:
            return BookingLink.objects.get(pk=link_id)
        except BookingLink.DoesNotExist as exc:
            raise BookingLinkNotFoundError() from exc

    def _get_connection(self, connection_id: UUID) -> CalendarConnection:
        try:
            return CalendarConnection.objects.get(pk=connection_id)
        except CalendarConnection.DoesNotExist as exc:
            raise CalendarConnectionNotFoundError() from exc

    def _get_reminder(self, reminder_id: UUID) -> MeetingReminder:
        try:
            return MeetingReminder.objects.get(pk=reminder_id)
        except MeetingReminder.DoesNotExist as exc:
            raise ReminderNotFoundError() from exc

    @staticmethod
    def _meeting_dto(m: Meeting) -> MeetingDTO:
        return MeetingDTO(
            id=m.id,
            organization_id=m.organization_id,
            title=m.title,
            description=m.description,
            starts_at=m.starts_at,
            ends_at=m.ends_at,
            timezone=m.timezone,
            location=m.location,
            meeting_url=m.meeting_url,
            provider=m.provider,
            status=m.status,
            organizer_id=m.organizer_id,
            attendees=m.attendees or [],
            created_at=m.created_at,
            updated_at=m.updated_at,
            agenda=m.agenda or "",
            minutes=m.minutes or "",
            action_items=m.action_items or [],
        )

    @staticmethod
    def _connection_dto(c: CalendarConnection) -> CalendarConnectionDTO:
        return CalendarConnectionDTO(
            id=c.id,
            organization_id=c.organization_id,
            user_id=c.user_id,
            provider=c.provider,
            status=c.status,
            metadata=c.metadata or {},
            expires_at=c.expires_at,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )

    @staticmethod
    def _booking_link_dto(b: BookingLink) -> BookingLinkDTO:
        return BookingLinkDTO(
            id=b.id,
            organization_id=b.organization_id,
            user_id=b.user_id,
            slug=b.slug,
            duration_minutes=b.duration_minutes,
            buffer_minutes=b.buffer_minutes,
            availability=b.availability or {},
            is_active=b.is_active,
            created_at=b.created_at,
            updated_at=b.updated_at,
        )

    @staticmethod
    def _booking_dto(b: Booking) -> BookingDTO:
        return BookingDTO(
            id=b.id,
            booking_link_id=b.booking_link_id,
            invitee_name=b.invitee_name,
            invitee_email=b.invitee_email,
            starts_at=b.starts_at,
            ends_at=b.ends_at,
            status=b.status,
            meeting_id=b.meeting_id,
            created_at=b.created_at,
            updated_at=b.updated_at,
        )

    @staticmethod
    def _reminder_dto(r: MeetingReminder) -> ReminderDTO:
        return ReminderDTO(
            id=r.id,
            meeting_id=r.meeting_id,
            remind_at=r.remind_at,
            channel=r.channel,
            sent_at=r.sent_at,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
