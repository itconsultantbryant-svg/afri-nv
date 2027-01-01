from __future__ import annotations

from apps.communications.application.services import CommunicationsService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_communications_service() -> CommunicationsService:
    return CommunicationsService(membership_repository=DjangoMembershipRepository())
