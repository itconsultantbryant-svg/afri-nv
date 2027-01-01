"""Organization localization: defaults, validation, and downstream defaults."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.core.domain.exceptions import ValidationError
from apps.organizations.application.dto import CreateOrganizationDTO, UpdateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Organization
from apps.procurement.infrastructure.dependencies import get_procurement_service


def _owner(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return User.objects.get(pk=user.id), org


@pytest.mark.django_db
@pytest.mark.integration
def test_localization_defaults_and_update_via_api() -> None:
    user, org = _owner("loc-default@novixa.ai", "loc-default")
    assert org.country == "Liberia"
    assert org.base_currency == "USD"
    assert org.timezone == "Africa/Monrovia"
    assert org.financial_year_start_month == 1

    client = APIClient()
    client.force_authenticate(user=user)
    updated = client.patch(
        f"/api/v1/organizations/{org.id}/",
        {
            "country": "Ghana",
            "base_currency": "GHS",
            "timezone": "Africa/Accra",
            "financial_year_start_month": 4,
        },
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK, updated.data
    assert updated.data["country"] == "Ghana"
    assert updated.data["base_currency"] == "GHS"
    assert updated.data["timezone"] == "Africa/Accra"
    assert updated.data["financial_year_start_month"] == 4

    # Invalid values are rejected.
    bad_tz = client.patch(
        f"/api/v1/organizations/{org.id}/",
        {"timezone": "Mars/Olympus"},
        format="json",
    )
    assert bad_tz.status_code == status.HTTP_400_BAD_REQUEST

    service = get_organization_service()
    with pytest.raises(ValidationError):
        service.update(
            user.id,
            org.id,
            UpdateOrganizationDTO(financial_year_start_month=13),
        )
    with pytest.raises(ValidationError):
        service.update(
            user.id,
            org.id,
            UpdateOrganizationDTO(base_currency="XXX"),
        )


@pytest.mark.django_db
@pytest.mark.unit
def test_create_org_with_localization_fields() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="loc-create@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id,
        CreateOrganizationDTO(
            name="Nairobi Co",
            slug="loc-nairobi",
            country="Kenya",
            base_currency="KES",
            timezone="Africa/Nairobi",
            financial_year_start_month=7,
        ),
    )
    assert (org.country, org.base_currency, org.timezone) == (
        "Kenya",
        "KES",
        "Africa/Nairobi",
    )
    assert org.financial_year_start_month == 7


@pytest.mark.django_db
@pytest.mark.unit
def test_procurement_and_meeting_defaults_use_org_localization() -> None:
    user, org = _owner("loc-use@novixa.ai", "loc-use")
    get_organization_service().update(
        user.id,
        org.id,
        UpdateOrganizationDTO(base_currency="KES", timezone="Africa/Nairobi"),
    )

    procurement = get_procurement_service()
    request = procurement.create_request(
        user.id, org.id, {"title": "Desks", "quantity": "2", "estimated_unit_cost": "100"}
    )
    assert request.currency == "KES"

    from apps.meetings.infrastructure.dependencies import get_meeting_service

    now = timezone.now()
    meeting = get_meeting_service().create_meeting(
        user.id,
        org.id,
        {
            "title": "Planning",
            "starts_at": now + timedelta(hours=1),
            "ends_at": now + timedelta(hours=2),
        },
    )
    assert meeting.timezone == "Africa/Nairobi"

    stored = Organization.objects.get(pk=org.id)
    assert stored.base_currency == "KES"
    assert stored.timezone == "Africa/Nairobi"
