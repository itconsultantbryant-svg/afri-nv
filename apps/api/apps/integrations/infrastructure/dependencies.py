from __future__ import annotations

from apps.integrations.application.services import IntegrationsService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_integrations_service() -> IntegrationsService:
    return IntegrationsService(membership_repository=DjangoMembershipRepository())
