from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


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
def test_purchase_request_approval_and_inventory_movements() -> None:
    _, org, client = _tenant("proc@novixa.ai", "proc-org")
    empty_summary = client.get(f"/api/v1/procurement/summary/?organization_id={org.id}")
    assert empty_summary.status_code == status.HTTP_200_OK
    assert empty_summary.data["inventory_value"] == "0.00"
    pr = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Office supplies",
            "category": "office",
            "quantity": "10",
            "estimated_unit_cost": "15.50",
            "required_by": "2026-12-31",
        },
        format="json",
    )
    assert pr.status_code == status.HTTP_201_CREATED, pr.data
    assert pr.data["estimated_total"] == "155.00"
    assert pr.data["status"] == "pending"
    request_id = pr.data["id"]

    approved = client.post(
        f"/api/v1/procurement/requests/{request_id}/approve/?organization_id={org.id}",
        {"notes": "Within budget"},
        format="json",
    )
    assert approved.status_code == status.HTTP_200_OK, approved.data
    assert approved.data["status"] == "approved"
    ordered = client.post(
        f"/api/v1/procurement/requests/{request_id}/order/?organization_id={org.id}",
        {},
        format="json",
    )
    assert ordered.status_code == status.HTTP_200_OK
    received = client.post(
        f"/api/v1/procurement/requests/{request_id}/receive/?organization_id={org.id}",
        {},
        format="json",
    )
    assert received.status_code == status.HTTP_200_OK

    item = client.post(
        "/api/v1/procurement/inventory/",
        {
            "organization_id": str(org.id),
            "sku": "PEN-001",
            "name": "Blue pens",
            "quantity": "5",
            "reorder_level": "10",
            "unit_cost": "2.00",
            "location": "Main store",
        },
        format="json",
    )
    assert item.status_code == status.HTTP_201_CREATED, item.data
    assert item.data["is_low_stock"] is True
    item_id = item.data["id"]

    movement = client.post(
        "/api/v1/procurement/movements/",
        {
            "organization_id": str(org.id),
            "item_id": item_id,
            "movement_type": "in",
            "quantity": "20",
            "reference": "PO-100",
        },
        format="json",
    )
    assert movement.status_code == status.HTTP_201_CREATED, movement.data
    refreshed = client.get(f"/api/v1/procurement/inventory/?organization_id={org.id}")
    assert refreshed.data[0]["quantity"] == "25.00"
    assert refreshed.data[0]["is_low_stock"] is False

    oversell = client.post(
        "/api/v1/procurement/movements/",
        {
            "organization_id": str(org.id),
            "item_id": item_id,
            "movement_type": "out",
            "quantity": "999",
        },
        format="json",
    )
    assert oversell.status_code == status.HTTP_400_BAD_REQUEST
    summary = client.get(f"/api/v1/procurement/summary/?organization_id={org.id}")
    assert summary.data["inventory_value"] == "50.00"
