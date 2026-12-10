"""Finance dependency wiring."""

from __future__ import annotations

from apps.finance.application.services import FinanceService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_finance_service() -> FinanceService:
    return FinanceService(membership_repository=DjangoMembershipRepository())
