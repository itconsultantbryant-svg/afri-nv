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


@pytest.mark.django_db
@pytest.mark.integration
def test_purchase_order_and_goods_receipt_flow() -> None:
    _, org, client = _tenant("proc-po@novixa.ai", "proc-po-org")
    _, other_org, other_client = _tenant("proc-po-other@novixa.ai", "proc-po-other")

    pr = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Laptops",
            "quantity": "10",
            "estimated_unit_cost": "800.00",
            "vendor_name": "TechSupply",
        },
        format="json",
    )
    assert pr.status_code == status.HTTP_201_CREATED, pr.data
    request_id = pr.data["id"]

    # Cannot order against a still-pending request.
    early = client.post(
        "/api/v1/procurement/orders/",
        {"organization_id": str(org.id), "purchase_request_id": request_id},
        format="json",
    )
    assert early.status_code == status.HTTP_400_BAD_REQUEST

    approved = client.post(
        f"/api/v1/procurement/requests/{request_id}/approve/?organization_id={org.id}",
        {},
        format="json",
    )
    assert approved.status_code == status.HTTP_200_OK, approved.data

    item = client.post(
        "/api/v1/procurement/inventory/",
        {
            "organization_id": str(org.id),
            "sku": "LAP-14",
            "name": "Laptop 14in",
            "quantity": "0",
            "unit_cost": "800.00",
        },
        format="json",
    )
    assert item.status_code == status.HTTP_201_CREATED, item.data
    item_id = item.data["id"]

    order = client.post(
        "/api/v1/procurement/orders/",
        {
            "organization_id": str(org.id),
            "purchase_request_id": request_id,
            "item_id": item_id,
            "vendor_name": "TechSupply",
            "quantity": "10",
            "unit_cost": "790.00",
        },
        format="json",
    )
    assert order.status_code == status.HTTP_201_CREATED, order.data
    assert order.data["order_no"].startswith("PO-")
    assert order.data["total"] == "7900.00"
    assert order.data["status"] == "issued"
    order_id = order.data["id"]

    requests_now = client.get(f"/api/v1/procurement/requests/?organization_id={org.id}")
    assert requests_now.data[0]["status"] == "ordered"

    # Partial delivery: 4 of 10 accepted.
    grn1 = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/?organization_id={org.id}",
        {"quantity_received": "4", "reference": "DLV-1"},
        format="json",
    )
    assert grn1.status_code == status.HTTP_201_CREATED, grn1.data
    assert grn1.data["receipt_no"].startswith("GRN-")

    orders = client.get(f"/api/v1/procurement/orders/?organization_id={org.id}")
    assert orders.data[0]["status"] == "partially_received"
    assert orders.data[0]["accepted_quantity"] == "4.00"
    assert orders.data[0]["remaining_quantity"] == "6.00"

    inventory = client.get(f"/api/v1/procurement/inventory/?organization_id={org.id}")
    assert inventory.data[0]["quantity"] == "4.00"
    assert inventory.data[0]["unit_cost"] == "790.00"

    # Over-receiving the remainder is rejected.
    over = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/?organization_id={org.id}",
        {"quantity_received": "7", "quantity_accepted": "7"},
        format="json",
    )
    assert over.status_code == status.HTTP_400_BAD_REQUEST

    # Damaged units: 6 received, 5 accepted completes the order quantity-wise
    # only when accepted reaches 10 — here accepted 5 leaves 1 outstanding.
    grn2 = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/?organization_id={org.id}",
        {"quantity_received": "6", "quantity_accepted": "5", "reference": "DLV-2"},
        format="json",
    )
    assert grn2.status_code == status.HTTP_201_CREATED, grn2.data
    grn3 = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/?organization_id={org.id}",
        {"quantity_received": "1", "quantity_accepted": "1"},
        format="json",
    )
    assert grn3.status_code == status.HTTP_201_CREATED, grn3.data

    orders = client.get(f"/api/v1/procurement/orders/?organization_id={org.id}")
    assert orders.data[0]["status"] == "received"
    requests_now = client.get(f"/api/v1/procurement/requests/?organization_id={org.id}")
    assert requests_now.data[0]["status"] == "received"

    receipts = client.get(f"/api/v1/procurement/receipts/?organization_id={org.id}")
    assert len(receipts.data) == 3

    summary = client.get(f"/api/v1/procurement/summary/?organization_id={org.id}")
    assert summary.data["purchase_orders"] == 1
    assert summary.data["open_orders"] == 0
    assert summary.data["goods_receipts"] == 3

    # Tenant isolation: the other org sees no orders and cannot order against
    # this org's request.
    other_orders = other_client.get(f"/api/v1/procurement/orders/?organization_id={other_org.id}")
    assert other_orders.data == []
    cross = other_client.post(
        "/api/v1/procurement/orders/",
        {"organization_id": str(other_org.id), "purchase_request_id": request_id},
        format="json",
    )
    assert cross.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
@pytest.mark.integration
def test_cancel_order_reopens_purchase_request() -> None:
    _, org, client = _tenant("proc-cancel@novixa.ai", "proc-cancel-org")
    pr = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Chairs",
            "quantity": "20",
            "estimated_unit_cost": "50.00",
        },
        format="json",
    )
    request_id = pr.data["id"]
    client.post(
        f"/api/v1/procurement/requests/{request_id}/approve/?organization_id={org.id}",
        {},
        format="json",
    )
    order = client.post(
        "/api/v1/procurement/orders/",
        {"organization_id": str(org.id), "purchase_request_id": request_id},
        format="json",
    )
    assert order.status_code == status.HTTP_201_CREATED, order.data
    order_id = order.data["id"]

    cancelled = client.post(
        f"/api/v1/procurement/orders/{order_id}/cancel/?organization_id={org.id}",
        {"notes": "Vendor out of stock"},
        format="json",
    )
    assert cancelled.status_code == status.HTTP_200_OK, cancelled.data
    assert cancelled.data["status"] == "cancelled"

    requests_now = client.get(f"/api/v1/procurement/requests/?organization_id={org.id}")
    assert requests_now.data[0]["status"] == "approved"
