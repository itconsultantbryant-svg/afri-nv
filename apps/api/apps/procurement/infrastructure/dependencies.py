from __future__ import annotations

from apps.organizations.infrastructure.repositories import DjangoMembershipRepository
from apps.procurement.application.services import ProcurementService


def get_procurement_service() -> ProcurementService:
    return ProcurementService(membership_repository=DjangoMembershipRepository())
