from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.dashboard.infrastructure.models import Notification
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Membership, Organization


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))
    return User.objects.get(pk=user.id), org, client


def _add_member(org, email: str, role: str = "member"):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    user = User.objects.get(pk=user.id)
    Membership.objects.create(
        organization=Organization.objects.get(pk=org.id), user=user, role=role
    )
    client = APIClient()
    client.force_authenticate(user=user)
    return user, client


@pytest.mark.django_db
@pytest.mark.integration
def test_channels_seed_post_and_unread_flow() -> None:
    _owner, org, client = _tenant("comms-owner@novixa.ai", "comms-owner")
    member, member_client = _add_member(org, "comms-member@novixa.ai")

    listed = client.get(f"/api/v1/communications/channels/?organization_id={org.id}")
    assert listed.status_code == status.HTTP_200_OK, listed.data
    names = {row["name"]: row for row in listed.data}
    assert {"announcements", "general"} <= set(names)
    assert names["announcements"]["kind"] == "announcement"
    assert names["announcements"]["unread_count"] == 0
    general_id = names["general"]["id"]

    posted = member_client.post(
        "/api/v1/communications/messages/",
        {"organization_id": str(org.id), "channel_id": general_id, "body": "Kickoff at 9am"},
        format="json",
    )
    assert posted.status_code == status.HTTP_201_CREATED, posted.data
    assert posted.data["sender_id"] == str(member.id)

    # Owner sees one unread in #general; sender sees none.
    listed = client.get(f"/api/v1/communications/channels/?organization_id={org.id}")
    general = next(row for row in listed.data if row["name"] == "general")
    assert general["unread_count"] == 1
    assert "Kickoff at 9am" in general["last_message"]["body"]

    marked = client.post(
        "/api/v1/communications/read/",
        {"organization_id": str(org.id), "channel_id": general_id},
        format="json",
    )
    assert marked.status_code == status.HTTP_200_OK, marked.data
    assert marked.data["marked_read"] == 1
    again = client.post(
        "/api/v1/communications/read/",
        {"organization_id": str(org.id), "channel_id": general_id},
        format="json",
    )
    assert again.data["marked_read"] == 0

    thread = client.get(
        f"/api/v1/communications/channels/{general_id}/messages/?organization_id={org.id}"
    )
    assert thread.status_code == status.HTTP_200_OK
    assert [m["body"] for m in thread.data] == ["Kickoff at 9am"]


@pytest.mark.django_db
@pytest.mark.integration
def test_announcements_restricted_and_notifies_members() -> None:
    _owner, org, client = _tenant("comms-ann@novixa.ai", "comms-ann")
    member, member_client = _add_member(org, "comms-ann-member@novixa.ai")

    listed = client.get(f"/api/v1/communications/channels/?organization_id={org.id}")
    announcements_id = next(r for r in listed.data if r["name"] == "announcements")["id"]

    denied = member_client.post(
        "/api/v1/communications/messages/",
        {
            "organization_id": str(org.id),
            "channel_id": announcements_id,
            "body": "I announce myself",
        },
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN

    posted = client.post(
        "/api/v1/communications/messages/",
        {
            "organization_id": str(org.id),
            "channel_id": announcements_id,
            "body": "Office closed on Friday",
        },
        format="json",
    )
    assert posted.status_code == status.HTTP_201_CREATED, posted.data

    notification = Notification.objects.filter(
        user=member, organization_id=org.id, title__contains="Announcement"
    ).first()
    assert notification is not None
    assert "Office closed" in notification.body
    assert notification.link == "/communications"


@pytest.mark.django_db
@pytest.mark.integration
def test_direct_messages_contacts_and_validation() -> None:
    owner, org, client = _tenant("comms-dm@novixa.ai", "comms-dm")
    member, member_client = _add_member(org, "comms-dm-member@novixa.ai")
    _viewer, viewer_client = _add_member(org, "comms-dm-viewer@novixa.ai", role="viewer")

    sent = client.post(
        "/api/v1/communications/messages/",
        {
            "organization_id": str(org.id),
            "recipient_id": str(member.id),
            "body": "Please review Q3",
        },
        format="json",
    )
    assert sent.status_code == status.HTTP_201_CREATED, sent.data

    # Recipient sees unread in contacts and a notification.
    contacts = member_client.get(f"/api/v1/communications/direct/?organization_id={org.id}")
    assert contacts.status_code == status.HTTP_200_OK, contacts.data
    owner_row = next(c for c in contacts.data if c["user_id"] == str(owner.id))
    assert owner_row["unread_count"] == 1
    assert "Please review Q3" in owner_row["last_message"]
    assert Notification.objects.filter(user=member, title__contains="direct message").exists()

    reply = member_client.post(
        "/api/v1/communications/messages/",
        {"organization_id": str(org.id), "recipient_id": str(owner.id), "body": "Sent!"},
        format="json",
    )
    assert reply.status_code == status.HTTP_201_CREATED, reply.data

    thread = client.get(
        f"/api/v1/communications/direct/{member.id}/messages/?organization_id={org.id}"
    )
    assert [m["body"] for m in thread.data] == ["Please review Q3", "Sent!"]

    marked = member_client.post(
        "/api/v1/communications/read/",
        {"organization_id": str(org.id), "user_id": str(owner.id)},
        format="json",
    )
    assert marked.data["marked_read"] == 1

    # Self-DM and non-member DM are rejected.
    self_dm = client.post(
        "/api/v1/communications/messages/",
        {"organization_id": str(org.id), "recipient_id": str(owner.id), "body": "hi me"},
        format="json",
    )
    assert self_dm.status_code == status.HTTP_400_BAD_REQUEST

    outsider, outsider_org, _ = _tenant("comms-out@novixa.ai", "comms-out")
    bad_dm = client.post(
        "/api/v1/communications/messages/",
        {"organization_id": str(org.id), "recipient_id": str(outsider.id), "body": "wrong org"},
        format="json",
    )
    assert bad_dm.status_code == status.HTTP_400_BAD_REQUEST
    assert outsider_org.id != org.id

    # Viewers can read but not post.
    viewer_channels = viewer_client.get(
        f"/api/v1/communications/channels/?organization_id={org.id}"
    )
    assert viewer_channels.status_code == status.HTTP_200_OK
    viewer_post = viewer_client.post(
        "/api/v1/communications/messages/",
        {"organization_id": str(org.id), "recipient_id": str(owner.id), "body": "viewer speaking"},
        format="json",
    )
    assert viewer_post.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
@pytest.mark.integration
def test_create_department_channel_and_duplicate_guard() -> None:
    _owner, org, client = _tenant("comms-dept@novixa.ai", "comms-dept")
    _member, member_client = _add_member(org, "comms-dept-member@novixa.ai")

    created = member_client.post(
        "/api/v1/communications/channels/",
        {
            "organization_id": str(org.id),
            "name": "Finance",
            "kind": "department",
            "department": "Finance",
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED, created.data
    assert created.data["name"] == "finance"

    dupe = client.post(
        "/api/v1/communications/channels/",
        {"organization_id": str(org.id), "name": "finance", "kind": "department"},
        format="json",
    )
    assert dupe.status_code == status.HTTP_400_BAD_REQUEST
