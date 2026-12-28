from __future__ import annotations

from apps.hr.application.services import HrService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_hr_service() -> HrService:
    return HrService(membership_repository=DjangoMembershipRepository())
