from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.integrations.infrastructure.models import IntegrationConnection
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
def test_integration_catalog_connect_test_disconnect() -> None:
    _, org, client = _tenant("integrations@novixa.ai", "integrations-org")
    catalog = client.get(f"/api/v1/integrations/catalog/?organization_id={org.id}")
    assert catalog.status_code == status.HTTP_200_OK
    assert len(catalog.data["integrations"]) >= 15
    assert catalog.data["connected_count"] == 0

    missing = client.post(
        "/api/v1/integrations/connections/connect/",
        {
            "organization_id": str(org.id),
            "provider": "n8n",
            "config": {},
            "credentials": {},
        },
        format="json",
    )
    assert missing.status_code == status.HTTP_400_BAD_REQUEST

    connected = client.post(
        "/api/v1/integrations/connections/connect/",
        {
            "organization_id": str(org.id),
            "provider": "n8n",
            "config": {"base_url": "https://n8n.example.com"},
            "credentials": {"api_key": "super-secret-key"},
        },
        format="json",
    )
    assert connected.status_code == status.HTTP_201_CREATED, connected.data
    assert connected.data["status"] == "active"
    assert "credentials" not in connected.data

    conn = IntegrationConnection.objects.get(organization_id=org.id, provider="n8n")
    assert conn.credentials_encrypted
    assert "super-secret-key" not in conn.credentials_encrypted

    tested = client.post(
        f"/api/v1/integrations/connections/n8n/test/?organization_id={org.id}",
        {},
        format="json",
    )
    assert tested.status_code == status.HTTP_200_OK
    assert tested.data["ok"] is True

    events = client.get(f"/api/v1/integrations/events/?organization_id={org.id}")
    assert events.status_code == status.HTTP_200_OK
    assert len(events.data) >= 2
    assert all(event["event_type"] in {"connect", "test"} for event in events.data)

    disconnected = client.post(
        f"/api/v1/integrations/connections/n8n/disconnect/?organization_id={org.id}",
        {},
        format="json",
    )
    assert disconnected.status_code == status.HTTP_200_OK
    assert disconnected.data["status"] == "disconnected"
    assert disconnected.data["has_credentials"] is False


@pytest.mark.django_db
@pytest.mark.integration
def test_viewer_cannot_connect_integration_and_tenant_isolation() -> None:
    _, org, client = _tenant("integrations-other@novixa.ai", "integrations-other")
    connected = client.post(
        "/api/v1/integrations/connections/connect/",
        {
            "organization_id": str(org.id),
            "provider": "gmail",
            "config": {},
            "credentials": {},
        },
        format="json",
    )
    assert connected.status_code == status.HTTP_201_CREATED

    _, other_org, other_client = _tenant("integrations-second@novixa.ai", "integrations-second")
    denied = other_client.post(
        "/api/v1/integrations/connections/connect/",
        {
            "organization_id": str(org.id),
            "provider": "gmail",
        },
        format="json",
    )
    assert denied.status_code == status.HTTP_403_FORBIDDEN
    other_catalog = other_client.get(
        f"/api/v1/integrations/catalog/?organization_id={other_org.id}"
    )
    assert other_catalog.data["connected_count"] == 0
