"""Meetings service tests."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.meetings.infrastructure.dependencies import get_meeting_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.unit
def test_meetings_create_and_link() -> None:
    auth = get_auth_service()
    user, _tokens = auth.register(
        RegisterUserDTO(email="meetings@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Meet Org", slug="meet-org")
    )
    service = get_meeting_service()
    starts = timezone.now() + timedelta(hours=2)
    meeting = service.create_meeting(
        user.id,
        org.id,
        {
            "title": "Kickoff",
            "starts_at": starts,
            "ends_at": starts + timedelta(minutes=30),
            "provider": "zoom",
        },
    )
    assert meeting.title == "Kickoff"
    linked = service.create_meeting_link(user.id, meeting.id)
    assert "zoom.us" in linked.meeting_url


@pytest.mark.django_db
@pytest.mark.unit
def test_google_meet_link_requires_google_connection() -> None:
    from apps.core.domain.exceptions import ValidationError

    auth = get_auth_service()
    user, _tokens = auth.register(
        RegisterUserDTO(email="meet-needs-google@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Meet Needs Google", slug="meet-needs-google")
    )
    service = get_meeting_service()
    starts = timezone.now() + timedelta(hours=1)
    meeting = service.create_meeting(
        user.id,
        org.id,
        {
            "title": "Google Meet sync",
            "starts_at": starts,
            "ends_at": starts + timedelta(minutes=30),
            "provider": "meet",
        },
    )

    with pytest.raises(ValidationError):
        service.create_meeting_link(user.id, meeting.id)


@pytest.mark.django_db
@pytest.mark.unit
def test_generate_agenda_minutes_and_action_item_tasks(monkeypatch) -> None:
    auth = get_auth_service()
    user, _tokens = auth.register(
        RegisterUserDTO(email="notes@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Notes Org", slug="notes-org")
    )
    service = get_meeting_service()
    starts = timezone.now() + timedelta(hours=2)
    meeting = service.create_meeting(
        user.id,
        org.id,
        {"title": "Planning", "starts_at": starts, "description": "Q3 roadmap"},
    )

    # Agenda generation saves editable text.
    monkeypatch.setattr(
        "infrastructure.ai.llm.complete",
        lambda prompt, system="", organization_id=None: "## Objectives\n- Ship roadmap",
    )
    with_agenda = service.generate_notes(user.id, meeting.id, "agenda")
    assert "Objectives" in with_agenda.agenda

    # Minutes require a transcript.
    from apps.core.domain.exceptions import ValidationError

    with pytest.raises(ValidationError):
        service.generate_notes(user.id, meeting.id, "minutes", transcript="")

    # Minutes generation parses JSON action items.
    monkeypatch.setattr(
        "infrastructure.ai.llm.complete",
        lambda prompt, system="", organization_id=None: (
            '{"minutes": "## Decisions\\n- Launch in Nov", '
            '"action_items": [{"title": "Draft launch plan", "due_date": "2027-01-15"}, '
            '{"title": "Book venue"}]}'
        ),
    )
    with_minutes = service.generate_notes(
        user.id, meeting.id, "minutes", transcript="We agreed to launch in November..."
    )
    assert "Launch in Nov" in with_minutes.minutes
    assert [item["title"] for item in with_minutes.action_items] == [
        "Draft launch plan",
        "Book venue",
    ]
    assert with_minutes.action_items[0]["due_date"] == "2027-01-15"

    # Action items become Project tasks exactly once.
    from apps.projects.infrastructure.models import ProjectTask

    result = service.create_action_item_tasks(user.id, meeting.id)
    assert result["created"] == 2
    assert all(item.get("task_id") for item in result["action_items"])
    assert ProjectTask.objects.filter(organization_id=org.id).count() == 2

    again = service.create_action_item_tasks(user.id, meeting.id)
    assert again["created"] == 0
    assert ProjectTask.objects.filter(organization_id=org.id).count() == 2
