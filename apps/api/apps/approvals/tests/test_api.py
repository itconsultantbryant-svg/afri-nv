from __future__ import annotations

from datetime import date

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.finance.infrastructure.models import ApprovalRequest
from apps.hr.infrastructure.dependencies import get_hr_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Membership, Organization
from apps.procurement.infrastructure.dependencies import get_procurement_service


def _user(email: str) -> User:
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    return User.objects.get(pk=user.id)


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
@pytest.mark.integration
def test_unified_approvals_aggregation_roles_and_self_approval() -> None:
    owner = _user("approvals-owner@novixa.ai")
    org_dto = get_organization_service().create(
        owner.id, CreateOrganizationDTO(name="Approvals Org", slug="approvals-org")
    )
    org = Organization.objects.get(pk=org_dto.id)
    admin = _user("approvals-admin@novixa.ai")
    viewer = _user("approvals-viewer@novixa.ai")
    Membership.objects.create(organization=org, user=admin, role="admin")
    Membership.objects.create(organization=org, user=viewer, role="viewer")

    # Finance approval requested by owner.
    finance_request = ApprovalRequest.objects.create(
        organization=org,
        entity_type="expense",
        entity_id=owner.id,
        action="create",
        title="Pay office rent",
        description="Monthly rent",
        amount="500.00",
        currency="USD",
        requested_by=owner,
    )

    # HR leave requested by owner.
    hr = get_hr_service()
    employee = hr.create_employee(
        owner.id,
        org.id,
        {"first_name": "Ada", "last_name": "Lovelace", "position": "Engineer"},
    )
    leave = hr.create_leave(
        owner.id,
        org.id,
        {
            "employee_id": employee.id,
            "leave_type": "annual",
            "start_date": date(2026, 2, 1),
            "end_date": date(2026, 2, 3),
            "reason": "Family trip",
        },
    )

    # Procurement purchase request requested by owner.
    procurement = get_procurement_service()
    purchase = procurement.create_request(
        owner.id,
        org.id,
        {"title": "New laptops", "quantity": "2", "estimated_unit_cost": "1200.00"},
    )

    owner_client = _client(owner)
    listed = owner_client.get(f"/api/v1/approvals/?organization_id={org.id}")
    assert listed.status_code == status.HTTP_200_OK, listed.data
    sources = {item["source"] for item in listed.data}
    assert {"finance", "hr", "procurement"}.issubset(sources)
    assert len(listed.data) == 3

    summary = owner_client.get(f"/api/v1/approvals/summary/?organization_id={org.id}")
    assert summary.status_code == status.HTTP_200_OK
    assert summary.data["pending"] == 3
    assert summary.data["pending_by_source"]["finance"] == 1
    assert summary.data["pending_by_source"]["hr"] == 1
    assert summary.data["pending_by_source"]["procurement"] == 1

    filtered = owner_client.get(
        f"/api/v1/approvals/?organization_id={org.id}&source=hr&status=pending"
    )
    assert [item["source"] for item in filtered.data] == ["hr"]

    # Maker-checker: owner cannot decide a request they created through the unified center.
    self_attempt = owner_client.post(
        f"/api/v1/approvals/finance/{finance_request.id}/decide/",
        {"organization_id": str(org.id), "decision": "approve"},
        format="json",
    )
    assert self_attempt.status_code == status.HTTP_403_FORBIDDEN
    finance_request.refresh_from_db()
    assert finance_request.status == ApprovalRequest.Status.PENDING

    # Non-approver viewer cannot decide and does not see decisions applied.
    viewer_client = _client(viewer)
    denied = viewer_client.post(
        f"/api/v1/approvals/hr/{leave.id}/decide/",
        {"organization_id": str(org.id), "decision": "approve"},
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN

    # Admin can decide HR and procurement requests (requested by owner, not admin).
    admin_client = _client(admin)
    leave_decision = admin_client.post(
        f"/api/v1/approvals/hr/{leave.id}/decide/",
        {"organization_id": str(org.id), "decision": "approve", "notes": "Approved"},
        format="json",
    )
    assert leave_decision.status_code == status.HTTP_200_OK, leave_decision.data
    assert leave_decision.data["status"] == "approved"
    assert leave_decision.data["decision_notes"] == "Approved"

    purchase_decision = admin_client.post(
        f"/api/v1/approvals/procurement/{purchase.id}/decide/",
        {"organization_id": str(org.id), "decision": "reject", "notes": "Use existing devices"},
        format="json",
    )
    assert purchase_decision.status_code == status.HTTP_200_OK, purchase_decision.data
    assert purchase_decision.data["status"] == "rejected"

    # Admin (different actor from requester) can decide the finance request too.
    finance_decision = admin_client.post(
        f"/api/v1/approvals/finance/{finance_request.id}/decide/",
        {"organization_id": str(org.id), "decision": "reject", "notes": "Duplicate"},
        format="json",
    )
    assert finance_decision.status_code == status.HTTP_200_OK, finance_decision.data
    assert finance_decision.data["status"] == "rejected"

    after = admin_client.get(f"/api/v1/approvals/summary/?organization_id={org.id}")
    assert after.data["pending"] == 0
    assert after.data["approved"] == 1
    assert after.data["rejected"] == 2
