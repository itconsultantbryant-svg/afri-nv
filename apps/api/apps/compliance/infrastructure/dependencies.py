from __future__ import annotations

from apps.compliance.application.services import ComplianceService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_compliance_service() -> ComplianceService:
    return ComplianceService(membership_repository=DjangoMembershipRepository())
