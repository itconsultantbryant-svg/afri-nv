from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.integration
def test_compliance_records_and_summary() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="compliance@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Comp Org", slug="comp-org")
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))

    created = client.post(
        "/api/v1/compliance/records/",
        {
            "organization_id": str(org.id),
            "title": "Business permit renewal",
            "category": "license",
            "status": "open",
            "risk_level": "high",
            "due_date": "2026-01-01",
            "owner_name": "Operations",
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED, created.data
    record_id = created.data["id"]

    summary = client.get(f"/api/v1/compliance/summary/?organization_id={org.id}")
    assert summary.status_code == status.HTTP_200_OK
    assert summary.data["open"] == 1
    assert summary.data["overdue"] >= 0

    closed = client.patch(
        f"/api/v1/compliance/records/{record_id}/?organization_id={org.id}",
        {"status": "compliant"},
        format="json",
    )
    assert closed.status_code == status.HTTP_200_OK
    assert closed.data["status"] == "compliant"
    assert closed.data["completed_at"] is not None

    filtered = client.get(f"/api/v1/compliance/records/?organization_id={org.id}&category=license")
    assert len(filtered.data) == 1
