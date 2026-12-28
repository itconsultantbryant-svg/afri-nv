from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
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
    return user, org, client


@pytest.mark.django_db
@pytest.mark.integration
def test_hr_employee_and_leave_flow() -> None:
    _, org, client = _tenant("hr@novixa.ai", "hr-org")
    created = client.post(
        "/api/v1/hr/employees/",
        {
            "organization_id": str(org.id),
            "first_name": "Ama",
            "last_name": "Johnson",
            "email": "ama@example.com",
            "department": "Finance",
            "position": "Accountant",
            "salary": "1200.00",
            "hire_date": "2026-01-10",
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED, created.data
    employee_id = created.data["id"]
    assert created.data["employee_no"].startswith("EMP-")

    leave = client.post(
        "/api/v1/hr/leave/",
        {
            "organization_id": str(org.id),
            "employee_id": employee_id,
            "leave_type": "annual",
            "start_date": "2026-12-01",
            "end_date": "2026-12-05",
            "reason": "Family visit",
        },
        format="json",
    )
    assert leave.status_code == status.HTTP_201_CREATED, leave.data
    assert leave.data["days"] == "5.0"
    leave_id = leave.data["id"]

    approved = client.post(
        f"/api/v1/hr/leave/{leave_id}/approve/?organization_id={org.id}",
        {"notes": "Approved"},
        format="json",
    )
    assert approved.status_code == status.HTTP_200_OK, approved.data
    assert approved.data["status"] == "approved"
    summary = client.get(f"/api/v1/hr/summary/?organization_id={org.id}")
    assert summary.status_code == status.HTTP_200_OK
    assert summary.data["employees"] == 1
    assert summary.data["pending_leave"] == 0

    # Second tenant cannot access this organization's HR records.
    _, other_org, other_client = _tenant("hr-other@novixa.ai", "hr-other")
    denied = other_client.get(f"/api/v1/hr/employees/?organization_id={org.id}")
    assert denied.status_code in {status.HTTP_403_FORBIDDEN, status.HTTP_400_BAD_REQUEST}
    assert other_org.id != org.id


@pytest.mark.django_db
@pytest.mark.integration
def test_viewer_cannot_write_hr_and_invalid_leave_rejected() -> None:
    _, org, client = _tenant("hr-viewer@novixa.ai", "hr-viewer-org")
    emp = client.post(
        "/api/v1/hr/employees/",
        {"organization_id": str(org.id), "first_name": "Kai", "last_name": "Moses"},
        format="json",
    )
    employee_id = emp.data["id"]
    bad_leave = client.post(
        "/api/v1/hr/leave/",
        {
            "organization_id": str(org.id),
            "employee_id": employee_id,
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
        format="json",
    )
    assert bad_leave.status_code == status.HTTP_400_BAD_REQUEST

    viewer = User.objects.create_user(email="hr-viewer-role@novixa.ai", password="securepass123")
    Membership.objects.create(
        user=viewer,
        organization=Organization.objects.get(pk=org.id),
        role=Membership.Role.VIEWER,
    )
    viewer_client = APIClient()
    viewer_client.force_authenticate(user=viewer)
    denied = viewer_client.post(
        "/api/v1/hr/employees/",
        {"organization_id": str(org.id), "first_name": "Nope"},
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN
