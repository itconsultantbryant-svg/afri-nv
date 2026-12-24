"""Meeting reminder job tests."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.dashboard.infrastructure.models import Notification
from apps.meetings.infrastructure.dependencies import get_meeting_service
from apps.meetings.infrastructure.models import MeetingReminder
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.unit
def test_due_meeting_reminder_notifies_organizer() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="meetremind@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Remind Org", slug="remind-org")
    )
    service = get_meeting_service()
    starts = timezone.now() + timedelta(hours=1)
    meeting = service.create_meeting(
        user.id,
        org.id,
        {
            "title": "Client call",
            "starts_at": starts,
            "ends_at": starts + timedelta(minutes=30),
            "meeting_url": "https://meet.google.com/abc-defg-hij",
        },
    )
    MeetingReminder.objects.create(
        meeting_id=meeting.id,
        remind_at=timezone.now() - timedelta(minutes=1),
        channel=MeetingReminder.Channel.IN_APP,
    )

    assert service.send_due_reminders() == 1
    note = Notification.objects.get(user_id=user.id, organization_id=org.id)
    assert "Client call" in note.title
    assert "https://meet.google.com/abc-defg-hij" in note.body
    assert note.link == "/meetings"
    assert MeetingReminder.objects.get(meeting_id=meeting.id).sent_at is not None

    assert service.send_due_reminders() == 0
    assert Notification.objects.filter(user_id=user.id).count() == 1
