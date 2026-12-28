from __future__ import annotations

from apps.approvals.application.services import ApprovalCenterService
from apps.organizations.infrastructure.repositories import DjangoMembershipRepository


def get_approval_center_service() -> ApprovalCenterService:
    return ApprovalCenterService(membership_repository=DjangoMembershipRepository())
