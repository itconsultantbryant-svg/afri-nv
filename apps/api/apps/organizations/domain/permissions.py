"""Organization permission constants matrix."""

from __future__ import annotations

from apps.organizations.domain.entities import MembershipRole

_OWNER = MembershipRole.OWNER
_ADMIN = MembershipRole.ADMIN
_MEMBER = MembershipRole.MEMBER
_ACCOUNTANT = MembershipRole.ACCOUNTANT
_APPROVER = MembershipRole.APPROVER
_VIEWER = MembershipRole.VIEWER

# Everyone who can read workspace data (read-only roles included).
_READ_ALL = frozenset({_OWNER, _ADMIN, _MEMBER, _ACCOUNTANT, _APPROVER, _VIEWER})
# Roles that may write general operational modules.
_OPERATE = frozenset({_OWNER, _ADMIN, _MEMBER})
_ADMINS = frozenset({_OWNER, _ADMIN})
_APPROVERS = frozenset({_OWNER, _ADMIN, _APPROVER})
_FINANCE_WRITERS = frozenset({_OWNER, _ADMIN, _MEMBER, _ACCOUNTANT})

# Permission → roles that may perform the action.
PERMISSIONS: dict[str, frozenset[str]] = {
    "organization.read": _READ_ALL,
    "organization.update": _ADMINS,
    "organization.delete": frozenset({_OWNER}),
    "members.read": _READ_ALL,
    "members.create": _ADMINS,
    "members.delete": _ADMINS,
    "invites.create": _ADMINS,
    "invites.read": _ADMINS,
    "invites.delete": _ADMINS,
    "workflows.create": _ADMINS,
    "workflows.read": _READ_ALL,
    "workflows.update": _ADMINS,
    "workflows.delete": _ADMINS,
    "automations.create": _ADMINS,
    "automations.read": _READ_ALL,
    "automations.run": _OPERATE,
    "documents.create": _OPERATE,
    "documents.read": _READ_ALL,
    "documents.delete": _ADMINS,
    "assistant.use": _APPROVERS | {_MEMBER, _ACCOUNTANT},
    "dashboard.read": _READ_ALL,
    "knowledge.create": _OPERATE,
    "knowledge.read": _READ_ALL,
    "knowledge.delete": _ADMINS,
    "crm.create": _OPERATE,
    "crm.read": _READ_ALL,
    "crm.update": _OPERATE,
    "crm.delete": _ADMINS,
    "support.create": _OPERATE,
    "support.read": _READ_ALL,
    "support.update": _OPERATE,
    "marketing.create": _OPERATE,
    "marketing.read": _READ_ALL,
    "reports.create": _OPERATE,
    "reports.read": _READ_ALL,
    "meetings.create": _OPERATE,
    "meetings.read": _READ_ALL,
    "agents.use": _OPERATE | {_ACCOUNTANT, _APPROVER},
    # Finance: viewers read, accountants/writes keep maker-checker approvals,
    # only owner/admin/approver may approve a maker-checker request.
    "finance.read": _READ_ALL,
    "finance.write": _FINANCE_WRITERS,
    "finance.approve": _APPROVERS,
    "finance.settings": _ADMINS,
    "billing.read": _READ_ALL,
    "billing.manage": _ADMINS,
    "analytics.read": _READ_ALL,
    "security.read": _ADMINS,
    "developer.manage": _ADMINS,
}


def role_has_permission(role: str, permission: str) -> bool:
    allowed = PERMISSIONS.get(permission)
    if allowed is None:
        return False
    return role in allowed
