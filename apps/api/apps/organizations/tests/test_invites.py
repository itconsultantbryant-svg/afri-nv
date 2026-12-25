"""Invitation link flow tests."""

from __future__ import annotations

from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.organizations.application.dto import AddMemberDTO, CreateOrganizationDTO
from apps.organizations.domain.exceptions import (
    AlreadyOrganizationMemberError,
    InsufficientRoleError,
    InvitationAlreadyAcceptedError,
    InvitationEmailMismatchError,
    InvitationExpiredError,
    InvitationNotFoundError,
)
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Invitation, Membership


def _owner(email: str, slug: str):
    owner, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        owner.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return owner, org


def _token(invite_url: str) -> str:
    return parse_qs(urlparse(invite_url).query)["token"][0]


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(FRONTEND_URL="https://www.novixaai.site")
def test_invite_link_created_without_temporary_password() -> None:
    owner, org = _owner("invite-owner@novixa.ai", "invite-owner")
    service = get_organization_service()

    invitation = service.create_invitation(
        owner.id,
        org.id,
        AddMemberDTO(email="Invitee@Example.com", role="admin", full_name="New Person"),
    )

    assert invitation.email == "invitee@example.com"
    assert invitation.status == "pending"
    assert invitation.invite_url.startswith("https://www.novixaai.site/invite?token=")
    # No login is pre-created with a temporary password.
    assert not User.objects.filter(email="invitee@example.com").exists()
    stored = Invitation.objects.get(pk=invitation.id)
    token = _token(invitation.invite_url)
    assert stored.token_hash != token
    assert len(stored.token_hash) == 64

    assert len(mail.outbox) == 1
    assert invitation.invite_url in mail.outbox[0].body


@pytest.mark.django_db
@pytest.mark.integration
@override_settings(FRONTEND_URL="https://www.novixaai.site")
def test_invite_api_create_preview_and_accept() -> None:
    owner, org = _owner("invite-api-owner@novixa.ai", "invite-api-owner")
    service = get_organization_service()
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=owner.id))

    create_resp = client.post(
        f"/api/v1/organizations/{org.id}/invites/",
        {"email": "teammate@novixa.ai", "role": "member", "full_name": "Team Mate"},
        format="json",
    )
    assert create_resp.status_code == status.HTTP_201_CREATED
    invite_url = create_resp.data["invite_url"]
    token = _token(invite_url)
    assert create_resp.data["status"] == "pending"

    pending = client.get(f"/api/v1/organizations/{org.id}/invites/")
    assert pending.status_code == status.HTTP_200_OK
    assert len(pending.data) == 1
    assert pending.data[0]["invite_url"] == ""

    # Public preview works without auth and reveals only invite metadata.
    anon = APIClient()
    preview = anon.get(f"/api/v1/organizations/invites/{token}/")
    assert preview.status_code == status.HTTP_200_OK
    assert preview.data["organization_name"] == "invite-api-owner Org"
    assert preview.data["email"] == "teammate@novixa.ai"

    # Accepting requires authentication and the matching email address.
    teammate, _ = get_auth_service().register(
        RegisterUserDTO(email="teammate@novixa.ai", password="securepass123")
    )
    other, _ = get_auth_service().register(
        RegisterUserDTO(email="someone-else@novixa.ai", password="securepass123")
    )
    other_client = APIClient()
    other_client.force_authenticate(user=User.objects.get(pk=other.id))
    mismatch = other_client.post(
        "/api/v1/organizations/invites/accept/", {"token": token}, format="json"
    )
    assert mismatch.status_code == status.HTTP_403_FORBIDDEN

    teammate_client = APIClient()
    teammate_client.force_authenticate(user=User.objects.get(pk=teammate.id))
    accepted = teammate_client.post(
        "/api/v1/organizations/invites/accept/", {"token": token}, format="json"
    )
    assert accepted.status_code == status.HTTP_200_OK
    assert accepted.data["id"] == str(org.id)

    membership = Membership.objects.get(user_id=teammate.id, organization_id=org.id)
    assert membership.role == "member"
    assert service.get_invitation(token).status == "accepted"

    # Single use.
    again = teammate_client.post(
        "/api/v1/organizations/invites/accept/", {"token": token}, format="json"
    )
    assert again.status_code == status.HTTP_409_CONFLICT


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(FRONTEND_URL="https://www.novixaai.site")
def test_invite_rules_expiry_membership_and_revoke() -> None:
    owner, org = _owner("invite-rules@novixa.ai", "invite-rules")
    service = get_organization_service()
    invitation = service.create_invitation(
        owner.id, org.id, AddMemberDTO(email="rules-invitee@novixa.ai", role="member")
    )
    token = _token(invitation.invite_url)

    # Already a member cannot be invited again.
    with pytest.raises(AlreadyOrganizationMemberError):
        service.create_invitation(owner.id, org.id, AddMemberDTO(email="invite-rules@novixa.ai"))

    # Expired token is rejected.
    Invitation.objects.filter(pk=invitation.id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )
    invitee, _ = get_auth_service().register(
        RegisterUserDTO(email="rules-invitee@novixa.ai", password="securepass123")
    )
    with pytest.raises(InvitationExpiredError):
        service.accept_invitation(invitee.id, token)

    # A member cannot create or revoke invitations.
    member = User.objects.create_user(email="plain-member@novixa.ai", password="securepass123")
    Membership.objects.create(user=member, organization_id=org.id, role=Membership.Role.MEMBER)
    with pytest.raises(InsufficientRoleError):
        service.create_invitation(member.id, org.id, AddMemberDTO(email="x@novixa.ai"))

    # Revoke pending invite; token no longer resolves.
    second = service.create_invitation(owner.id, org.id, AddMemberDTO(email="revoke-me@novixa.ai"))
    service.revoke_invitation(owner.id, org.id, second.id)
    with pytest.raises(InvitationNotFoundError):
        service.get_invitation(_token(second.invite_url))


@pytest.mark.django_db
@pytest.mark.unit
@override_settings(FRONTEND_URL="https://www.novixaai.site")
def test_accept_enforces_email_and_single_use_at_service_layer() -> None:
    owner, org = _owner("invite-match@novixa.ai", "invite-match")
    service = get_organization_service()
    invitation = service.create_invitation(
        owner.id, org.id, AddMemberDTO(email="match-me@novixa.ai", role="admin")
    )
    token = _token(invitation.invite_url)

    wrong, _ = get_auth_service().register(
        RegisterUserDTO(email="not-match@novixa.ai", password="securepass123")
    )
    with pytest.raises(InvitationEmailMismatchError):
        service.accept_invitation(wrong.id, token)

    invitee, _ = get_auth_service().register(
        RegisterUserDTO(email="match-me@novixa.ai", password="securepass123")
    )
    org_dto = service.accept_invitation(invitee.id, token)
    assert org_dto.id == org.id
    assert Membership.objects.get(user_id=invitee.id, organization_id=org.id).role == "admin"
    with pytest.raises(InvitationAlreadyAcceptedError):
        service.accept_invitation(invitee.id, token)


@pytest.mark.django_db
@pytest.mark.integration
@override_settings(FRONTEND_URL="https://www.novixaai.site")
def test_finance_roles_can_be_invited_and_assigned() -> None:
    owner, org = _owner("role-owner@novixa.ai", "role-owner")
    service = get_organization_service()
    owner_model = User.objects.get(pk=owner.id)

    for role, email in (
        ("accountant", "role-accountant@novixa.ai"),
        ("approver", "role-approver@novixa.ai"),
        ("viewer", "role-viewer@novixa.ai"),
    ):
        invitation = service.create_invitation(
            owner.id, org.id, AddMemberDTO(email=email, role=role)
        )
        assert invitation.role == role
        token = _token(invitation.invite_url)
        invitee, _ = get_auth_service().register(
            RegisterUserDTO(email=email, password="securepass123")
        )
        service.accept_invitation(invitee.id, token)
        assert Membership.objects.get(user_id=invitee.id, organization_id=org.id).role == role

    # Non-admin roles cannot manage members or change roles.
    accountant = Membership.objects.get(
        user__email="role-accountant@novixa.ai", organization_id=org.id
    )
    with pytest.raises(InsufficientRoleError):
        service.create_invitation(
            accountant.user_id, org.id, AddMemberDTO(email="another@novixa.ai", role="member")
        )
    with pytest.raises(InsufficientRoleError):
        service.update_member_role(accountant.user_id, org.id, accountant.id, "admin")

    # Owners can promote an existing member to a finance role via API.
    client = APIClient()
    client.force_authenticate(user=owner_model)
    response = client.patch(
        f"/api/v1/organizations/{org.id}/memberships/{accountant.id}/",
        {"role": "approver"},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.data["role"] == "approver"
    accountant.refresh_from_db()
    assert accountant.role == "approver"

    # Unknown roles are rejected.
    bad = client.patch(
        f"/api/v1/organizations/{org.id}/memberships/{accountant.id}/",
        {"role": "superuser"},
        format="json",
    )
    assert bad.status_code == status.HTTP_400_BAD_REQUEST
