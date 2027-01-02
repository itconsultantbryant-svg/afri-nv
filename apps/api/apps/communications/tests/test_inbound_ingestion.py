from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.communications.infrastructure.dependencies import get_communications_service
from apps.communications.infrastructure.models import Message
from apps.core.domain.exceptions import PermissionDeniedError, ValidationError
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
def test_inbound_ingestion_requires_configuration_and_secret() -> None:
    user, org = _tenant("comm-inbound@novixa.ai", "comm-inbound")
    svc = get_communications_service()
    channel = svc.create_channel(user.id, org.id, {"name": "support-email", "kind": "general"})

    with pytest.raises(ValidationError):
        svc.ingest_inbound(
            channel_id=channel.id, secret="x", sender="a@b.com", body="hi", source="email"
        )

    svc.configure_channel(
        user.id,
        org.id,
        channel.id,
        {
            "provider": "email",
            "inbound_secret": "topsecret",
            "external_address": "support@novixaai.site",
        },
    )
    channel.refresh_from_db()
    assert channel.provider == "email"
    assert channel.inbound_secret == "topsecret"  # stored for webhook verification

    with pytest.raises(PermissionDeniedError):
        svc.ingest_inbound(
            channel_id=channel.id, secret="wrong", sender="a@b.com", body="hi", source="email"
        )

    msg = svc.ingest_inbound(
        channel_id=channel.id,
        secret="topsecret",
        sender="customer@example.com",
        body="Hello from email",
        source="email",
        external_id="msg-1",
    )
    assert msg.sender_id is None
    assert msg.source == Message.Source.EMAIL
    assert msg.external_sender == "customer@example.com"
    assert msg.channel_id == channel.id
