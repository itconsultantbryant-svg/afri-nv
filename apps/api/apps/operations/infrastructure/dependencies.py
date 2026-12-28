from __future__ import annotations

from apps.operations.application.services import OperationsService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_operations_service() -> OperationsService:
    return OperationsService(membership_repository=DjangoMembershipRepository())
