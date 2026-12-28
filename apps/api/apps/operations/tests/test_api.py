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
    return User.objects.get(pk=user.id), Organization.objects.get(pk=org.id)


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
@pytest.mark.integration
def test_operations_crud_summary_and_isolation() -> None:
    owner, org = _tenant("ops-owner@novixa.ai", "ops-owner")
    outsider, other_org = _tenant("ops-outsider@novixa.ai", "ops-outsider")
    viewer = User.objects.create_user(email="ops-viewer@novixa.ai", password="securepass123")
    Membership.objects.create(organization=org, user=viewer, role="viewer")

    client = _client(owner)
    org_param = str(org.id)

    dept = client.post(
        "/api/v1/operations/departments/",
        {"organization_id": org_param, "name": "Operations", "code": "OPS"},
        format="json",
    )
    assert dept.status_code == status.HTTP_201_CREATED, dept.data
    assert dept.data["name"] == "Operations"

    asset = client.post(
        "/api/v1/operations/assets/",
        {
            "organization_id": org_param,
            "name": "Delivery van",
            "category": "vehicle",
            "purchase_cost": "12000.50",
            "current_value": "9000.00",
        },
        format="json",
    )
    assert asset.status_code == status.HTTP_201_CREATED, asset.data
    assert asset.data["asset_tag"].startswith("AST-")
    asset_id = asset.data["id"]

    # Duplicate explicit tag is rejected.
    dup = client.post(
        "/api/v1/operations/assets/",
        {
            "organization_id": org_param,
            "name": "Duplicate",
            "asset_tag": asset.data["asset_tag"],
        },
        format="json",
    )
    assert dup.status_code == status.HTTP_400_BAD_REQUEST

    lic = client.post(
        "/api/v1/operations/licenses/",
        {
            "organization_id": org_param,
            "name": "Workspace",
            "seats_total": 10,
            "seats_used": 7,
            "cost": "120.00",
            "billing_cycle": "annual",
            "renewal_date": "2026-01-10",
        },
        format="json",
    )
    assert lic.status_code == status.HTTP_201_CREATED, lic.data

    contract = client.post(
        "/api/v1/operations/contracts/",
        {
            "organization_id": org_param,
            "title": "Office lease",
            "counterparty": "Acme Properties",
            "contract_type": "lease",
            "value_amount": "24000.00",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
        },
        format="json",
    )
    assert contract.status_code == status.HTTP_201_CREATED, contract.data

    objective = client.post(
        "/api/v1/operations/objectives/",
        {
            "organization_id": org_param,
            "title": "Reduce delivery time",
            "target_value": "100",
            "current_value": "40",
        },
        format="json",
    )
    assert objective.status_code == status.HTTP_201_CREATED, objective.data
    assert objective.data["progress"] == 40
    assert objective.data["status"] == "on_track"
    objective_id = objective.data["id"]

    summary = client.get(f"/api/v1/operations/summary/?organization_id={org_param}")
    assert summary.status_code == status.HTTP_200_OK
    assert summary.data["departments"] == 1
    assert summary.data["assets"] == 1
    assert summary.data["asset_value"] == "9000.00"
    assert summary.data["licenses"] == 1
    assert summary.data["license_seats_used"] == 7
    assert summary.data["contracts"] == 1
    assert summary.data["objectives"] == 1
    assert summary.data["average_objective_progress"] == 40.0

    root_overview = client.get(f"/api/v1/operations/?organization_id={org_param}")
    assert root_overview.status_code == status.HTTP_200_OK
    assert root_overview.data["departments"] == 1

    patched = client.patch(
        f"/api/v1/operations/assets/{asset_id}/?organization_id={org_param}",
        {"status": "in_maintenance"},
        format="json",
    )
    assert patched.status_code == status.HTTP_200_OK
    assert patched.data["status"] == "in_maintenance"

    # Updating the objective recalculates progress and status.
    updated_obj = client.patch(
        f"/api/v1/operations/objectives/{objective_id}/?organization_id={org_param}",
        {"current_value": "100.00"},
        format="json",
    )
    assert updated_obj.status_code == status.HTTP_200_OK
    assert updated_obj.data["progress"] == 100
    assert updated_obj.data["status"] == "achieved"

    # Viewer can read but cannot mutate.
    viewer_client = _client(viewer)
    assert (
        viewer_client.get(f"/api/v1/operations/assets/?organization_id={org_param}").status_code
        == 200
    )
    denied = viewer_client.post(
        "/api/v1/operations/assets/",
        {"organization_id": org_param, "name": "Viewer asset"},
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN

    # Outsider organization cannot read or mutate tenant records.
    outsider_client = _client(outsider)
    assert outsider_client.get(
        f"/api/v1/operations/assets/{asset_id}/?organization_id={org_param}"
    ).status_code in {403, 404}
    assert outsider_client.get(
        f"/api/v1/operations/summary/?organization_id={org_param}"
    ).status_code in {403, 404}
    assert (
        outsider_client.get(f"/api/v1/operations/assets/?organization_id={other_org.id}").data == []
    )

    deleted = client.delete(f"/api/v1/operations/assets/{asset_id}/?organization_id={org_param}")
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
