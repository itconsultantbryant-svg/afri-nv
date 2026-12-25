"""RBAC and maker-checker tests for finance."""

from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.finance.infrastructure.models import (
    ApprovalRequest,
    FinanceAuditLog,
    Income,
    JournalEntry,
)
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Membership


def _user(email: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    return User.objects.get(pk=user.id)


def _member(org_id, user, role: str) -> Membership:
    return Membership.objects.create(organization_id=org_id, user=user, role=role)


@pytest.fixture
def workspace():
    owner = _user("finance-owner@novixa.ai")
    org = get_organization_service().create(
        owner.id, CreateOrganizationDTO(name="RBAC Org", slug="rbac-org")
    )
    accountant = _member(org.id, _user("finance-accountant@novixa.ai"), "accountant")
    approver = _member(org.id, _user("finance-approver@novixa.ai"), "approver")
    viewer = _member(org.id, _user("finance-viewer@novixa.ai"), "viewer")
    return {
        "owner": owner,
        "org": org,
        "accountant": accountant,
        "approver": approver,
        "viewer": viewer,
    }


def _api(user, method: str, path: str, data: dict | None = None, org_id=None):
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))
    url = path
    payload = dict(data or {})
    if org_id is not None:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}organization_id={org_id}"
        if method != "get":
            payload.setdefault("organization_id", str(org_id))
    return getattr(client, method)(url, payload, format="json")


@pytest.mark.django_db
@pytest.mark.integration
def test_viewer_read_only_and_approver_can_only_decide(workspace) -> None:
    org_id = workspace["org"].id
    viewer = workspace["viewer"].user
    approver = workspace["approver"].user

    assert _api(viewer, "get", "/api/v1/finance/income/", org_id=org_id).status_code == 200
    assert _api(viewer, "get", "/api/v1/finance/settings/", org_id=org_id).status_code == 200
    blocked = _api(
        viewer,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "50.00", "description": "viewer attempt"},
        org_id=org_id,
    )
    assert blocked.status_code == status.HTTP_403_FORBIDDEN
    assert not Income.objects.filter(description="viewer attempt").exists()
    assert (
        _api(
            viewer,
            "patch",
            "/api/v1/finance/settings/",
            {"maker_checker": False},
            org_id=org_id,
        ).status_code
        == 403
    )

    assert _api(approver, "get", "/api/v1/finance/income/", org_id=org_id).status_code == 200
    approver_write = _api(
        approver,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "50.00", "description": "approver attempt"},
        org_id=org_id,
    )
    assert approver_write.status_code == 403
    assert not Income.objects.filter(description="approver attempt").exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_accountant_is_maker_and_approver_decides(workspace) -> None:
    org_id = workspace["org"].id
    accountant = workspace["accountant"].user
    approver = workspace["approver"].user

    # Maker-checker is ON by default: even a small accountant entry queues.
    created = _api(
        accountant,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "25.00", "description": "Accountant sale"},
        org_id=org_id,
    )
    assert created.status_code == status.HTTP_201_CREATED
    income = Income.objects.get(pk=created.data["id"])
    assert income.status == Income.Status.PENDING
    approval = ApprovalRequest.objects.get(entity_type="income", entity_id=income.id)
    assert approval.status == ApprovalRequest.Status.PENDING
    assert approval.requested_by_id == accountant.id

    # Accountant cannot approve (self or otherwise); the attempt is audited.
    denied = _api(
        accountant,
        "post",
        f"/api/v1/finance/approvals/{approval.id}/approve/",
        {"notes": "self"},
        org_id=org_id,
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN
    assert FinanceAuditLog.objects.filter(
        action="approval.denied", entity_id=approval.id
    ).exists()

    queue = _api(approver, "get", "/api/v1/finance/approvals/", org_id=org_id)
    assert queue.status_code == 200
    assert any(str(row["id"]) == str(approval.id) for row in queue.data)

    approved = _api(
        approver,
        "post",
        f"/api/v1/finance/approvals/{approval.id}/approve/",
        {"notes": "verified"},
        org_id=org_id,
    )
    assert approved.status_code == status.HTTP_200_OK
    income.refresh_from_db()
    approval.refresh_from_db()
    assert income.status == Income.Status.APPROVED
    assert income.approved_by_id == approver.id
    assert approval.status == ApprovalRequest.Status.APPROVED
    assert income.journal_entry_id is not None
    assert JournalEntry.objects.filter(pk=income.journal_entry_id).exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_owner_high_value_entry_blocks_self_approval_and_allows_second_checker(
    workspace,
) -> None:
    org_id = workspace["org"].id
    owner = workspace["owner"]
    approver = workspace["approver"].user

    # Owner auto-approves at or below the default $1,000 limit.
    small = _api(
        owner,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "1000.00", "description": "Small owner sale"},
        org_id=org_id,
    )
    assert small.status_code == status.HTTP_201_CREATED
    assert Income.objects.get(pk=small.data["id"]).status == Income.Status.APPROVED

    # Above the limit a second checker is required.
    large = _api(
        owner,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "1500.00", "description": "Large owner sale"},
        org_id=org_id,
    )
    assert large.status_code == status.HTTP_201_CREATED
    income = Income.objects.get(pk=large.data["id"])
    assert income.status == Income.Status.PENDING
    approval = ApprovalRequest.objects.get(entity_type="income", entity_id=income.id)

    self_attempt = _api(
        owner,
        "post",
        f"/api/v1/finance/approvals/{approval.id}/approve/",
        {},
        org_id=org_id,
    )
    assert self_attempt.status_code == status.HTTP_400_BAD_REQUEST
    assert self_attempt.data["error"]["code"] == "maker_checker_violation"
    assert FinanceAuditLog.objects.filter(
        action="approval.self_approval_blocked", entity_id=approval.id
    ).exists()
    approval.refresh_from_db()
    assert approval.status == ApprovalRequest.Status.PENDING

    approved = _api(
        approver,
        "post",
        f"/api/v1/finance/approvals/{approval.id}/approve/",
        {},
        org_id=org_id,
    )
    assert approved.status_code == status.HTTP_200_OK
    income.refresh_from_db()
    assert income.status == Income.Status.APPROVED


@pytest.mark.django_db
@pytest.mark.integration
def test_owner_can_disable_maker_checker_and_settings_are_audited(workspace) -> None:
    org_id = workspace["org"].id
    owner = workspace["owner"]
    accountant = workspace["accountant"].user

    settings_before = _api(owner, "get", "/api/v1/finance/settings/", org_id=org_id)
    assert settings_before.status_code == 200
    assert settings_before.data["maker_checker"] is True
    assert settings_before.data["default_maker_checker"] is True
    assert settings_before.data["admin_auto_approve_limit"] == "1000.00"

    updated = _api(
        owner,
        "patch",
        "/api/v1/finance/settings/",
        {"maker_checker": False, "admin_auto_approve_limit": "250.00"},
        org_id=org_id,
    )
    assert updated.status_code == 200
    assert updated.data["maker_checker"] is False
    assert updated.data["admin_auto_approve_limit"] == "250.00"
    assert FinanceAuditLog.objects.filter(action="finance.settings_updated").exists()

    created = _api(
        accountant,
        "post",
        "/api/v1/finance/income/",
        {"category": "sales", "amount": "30.00", "description": "Auto-approved sale"},
        org_id=org_id,
    )
    assert created.status_code == status.HTTP_201_CREATED
    income = Income.objects.get(pk=created.data["id"])
    assert income.status == Income.Status.APPROVED
    assert not ApprovalRequest.objects.filter(entity_type="income", entity_id=income.id).exists()
