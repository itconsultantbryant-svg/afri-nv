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
def test_multiline_pr_po_and_partial_receiving() -> None:
    _, org, client = _tenant("proc-lines@novixa.ai", "proc-lines-org")
    org_q = f"?organization_id={org.id}"

    pens = client.post(
        "/api/v1/procurement/inventory/",
        {
            "organization_id": str(org.id),
            "sku": "PEN-1",
            "name": "Blue pens",
            "quantity": "0",
            "unit_cost": "2.00",
        },
        format="json",
    )
    assert pens.status_code == status.HTTP_201_CREATED, pens.data
    paper = client.post(
        "/api/v1/procurement/inventory/",
        {
            "organization_id": str(org.id),
            "sku": "PPR-1",
            "name": "A4 paper",
            "quantity": "0",
            "unit_cost": "6.00",
        },
        format="json",
    )
    assert paper.status_code == status.HTTP_201_CREATED, paper.data

    pr = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Office restock",
            "lines": [
                {"item_id": pens.data["id"], "quantity": "10", "estimated_unit_cost": "2.00"},
                {"item_id": paper.data["id"], "quantity": "5", "estimated_unit_cost": "6.00"},
            ],
        },
        format="json",
    )
    assert pr.status_code == status.HTTP_201_CREATED, pr.data
    assert len(pr.data["lines"]) == 2
    assert pr.data["lines"][0]["description"] == "Blue pens"
    assert pr.data["quantity"] == "15.00"
    assert pr.data["estimated_unit_cost"] == "3.33"
    request_id = pr.data["id"]

    approved = client.post(
        f"/api/v1/procurement/requests/{request_id}/approve/{org_q}", {}, format="json"
    )
    assert approved.status_code == status.HTTP_200_OK, approved.data

    # PO auto-copies approved PR lines.
    order = client.post(
        "/api/v1/procurement/orders/",
        {"organization_id": str(org.id), "purchase_request_id": request_id},
        format="json",
    )
    assert order.status_code == status.HTTP_201_CREATED, order.data
    lines = order.data["lines"]
    assert len(lines) == 2
    assert [line["quantity"] for line in lines] == ["10.00", "5.00"]
    order_id = order.data["id"]

    # Multi-line orders require per-line receipt quantities.
    ambiguous = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/{org_q}",
        {"quantity_received": "15"},
        format="json",
    )
    assert ambiguous.status_code == status.HTTP_400_BAD_REQUEST

    # Partial receipt of line 1 only, with 1 damaged unit.
    grn1 = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/{org_q}",
        {
            "lines": [
                {
                    "order_line_id": lines[0]["id"],
                    "quantity_received": "6",
                    "quantity_accepted": "5",
                }
            ]
        },
        format="json",
    )
    assert grn1.status_code == status.HTTP_201_CREATED, grn1.data
    assert len(grn1.data["lines"]) == 1
    assert grn1.data["quantity_accepted"] == "5.00"

    orders = client.get(f"/api/v1/procurement/orders/{org_q}")
    assert orders.data[0]["status"] == "partially_received"
    assert orders.data[0]["remaining_quantity"] == "10.00"

    inventory = {
        row["sku"]: row for row in client.get(f"/api/v1/procurement/inventory/{org_q}").data
    }
    assert inventory["PEN-1"]["quantity"] == "5.00"
    assert inventory["PPR-1"]["quantity"] == "0.00"

    # Over-receiving line 1 remainder is rejected.
    over = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/{org_q}",
        {
            "lines": [
                {
                    "order_line_id": lines[0]["id"],
                    "quantity_received": "6",
                    "quantity_accepted": "6",
                }
            ]
        },
        format="json",
    )
    assert over.status_code == status.HTTP_400_BAD_REQUEST

    # Final receipt of both remaining lines completes the order and PR.
    grn2 = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/{org_q}",
        {
            "lines": [
                {
                    "order_line_id": lines[0]["id"],
                    "quantity_received": "5",
                    "quantity_accepted": "5",
                },
                {
                    "order_line_id": lines[1]["id"],
                    "quantity_received": "5",
                    "quantity_accepted": "5",
                },
            ]
        },
        format="json",
    )
    assert grn2.status_code == status.HTTP_201_CREATED, grn2.data
    assert grn2.data["quantity_accepted"] == "10.00"

    orders = client.get(f"/api/v1/procurement/orders/{org_q}")
    assert orders.data[0]["status"] == "received"
    assert orders.data[0]["accepted_quantity"] == "15.00"
    requests_now = client.get(f"/api/v1/procurement/requests/{org_q}")
    assert requests_now.data[0]["status"] == "received"

    inventory = {
        row["sku"]: row for row in client.get(f"/api/v1/procurement/inventory/{org_q}").data
    }
    assert inventory["PEN-1"]["quantity"] == "10.00"
    assert inventory["PPR-1"]["quantity"] == "5.00"
    assert inventory["PPR-1"]["unit_cost"] == "6.00"

    receipts = client.get(f"/api/v1/procurement/receipts/{org_q}")
    assert len(receipts.data) == 2
    assert len(receipts.data[0]["lines"]) + len(receipts.data[1]["lines"]) == 3


@pytest.mark.django_db
@pytest.mark.integration
def test_multiline_validation_and_cross_tenant_isolation() -> None:
    _, org, client = _tenant("proc-lines2@novixa.ai", "proc-lines2-org")
    _, other_org, other_client = _tenant("proc-lines2x@novixa.ai", "proc-lines2-other")
    org_q = f"?organization_id={org.id}"

    bad = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Bad lines",
            "lines": [{"description": "No quantity", "estimated_unit_cost": "1.00"}],
        },
        format="json",
    )
    assert bad.status_code == status.HTTP_400_BAD_REQUEST

    pr = client.post(
        "/api/v1/procurement/requests/",
        {
            "organization_id": str(org.id),
            "title": "Two items",
            "lines": [
                {"description": "Cable", "quantity": "2", "estimated_unit_cost": "10.00"},
                {"description": "Adapter", "quantity": "3", "estimated_unit_cost": "4.00"},
            ],
        },
        format="json",
    )
    assert pr.status_code == status.HTTP_201_CREATED, pr.data
    assert pr.data["estimated_total"] == "32.00"
    client.post(f"/api/v1/procurement/requests/{pr.data['id']}/approve/{org_q}", {}, format="json")
    order = client.post(
        "/api/v1/procurement/orders/",
        {"organization_id": str(org.id), "purchase_request_id": pr.data["id"]},
        format="json",
    )
    assert order.status_code == status.HTTP_201_CREATED, order.data
    order_id = order.data["id"]
    first_line_id = order.data["lines"][0]["id"]

    # Other org cannot receive against this order's line.
    cross = other_client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/?organization_id={other_org.id}",
        {"lines": [{"order_line_id": first_line_id, "quantity_received": "1"}]},
        format="json",
    )
    assert cross.status_code in {status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND}

    # Duplicate line entries in one receipt are rejected when cumulative quantity exceeds remainder.
    dup = client.post(
        f"/api/v1/procurement/orders/{order_id}/receive/{org_q}",
        {
            "lines": [
                {
                    "order_line_id": first_line_id,
                    "quantity_received": "2",
                    "quantity_accepted": "2",
                },
                {
                    "order_line_id": first_line_id,
                    "quantity_received": "1",
                    "quantity_accepted": "1",
                },
            ]
        },
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST
