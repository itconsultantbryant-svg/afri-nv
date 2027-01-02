"""DRF permission classes for Novixa."""

from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.organizations.domain.permissions import membership_has_permission
from apps.organizations.infrastructure.models import Membership


class HasOrgRole(BasePermission):
    """
    Require authenticated membership with a permission key.

    Views should set ``org_permission`` (e.g. ``"invites.create"``) and resolve
    ``organization_id`` from kwargs (`org_id`) or query/body (`organization_id`).
    """

    message = "You do not have permission to perform this action in this organization."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        permission = getattr(view, "org_permission", None)
        if not permission:
            return True

        org_id = (
            view.kwargs.get("org_id")
            or request.query_params.get("organization_id")
            or request.data.get("organization_id")
        )
        if not org_id:
            return False

        membership = (
            Membership.objects.filter(user_id=request.user.id, organization_id=org_id)
            .select_related("custom_role")
            .only("role", "custom_role__permissions")
            .first()
        )
        if membership is None:
            return False
        return membership_has_permission(membership, permission)


class OrgRolePermission(IsAuthenticated):
    """Authenticated access plus organisation role guard for write requests.

    Reads are available to every member role (owner/admin/member/accountant/
    approver/viewer). Mutations are allowed for owner/admin/member; the
    finance-specialist roles are scoped to the finance module (approver can
    only decide approvals there, enforced in the finance service), and viewers
    are read-only. Auth/profile/notification endpoints remain usable by all.
    """

    message = "Your role does not allow this action."

    _EXEMPT_MODULES = {"accounts", "core", "platform_admin"}
    _EXEMPT_PATH_PARTS = ("/auth/", "/notifications/", "/health/")

    @staticmethod
    def _org_id(request: Request, view: APIView):
        for key in ("org_id", "organization_id"):
            value = view.kwargs.get(key)
            if value:
                return value
        value = request.query_params.get("organization_id")
        if not value and hasattr(request.data, "get"):
            value = request.data.get("organization_id")
        return value

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        module = (view.__class__.__module__ or "").split(".")
        app_module = module[1] if len(module) > 1 and module[0] == "apps" else ""
        if app_module in self._EXEMPT_MODULES:
            return True
        path = request.path or ""
        if any(part in path for part in self._EXEMPT_PATH_PARTS):
            return True
        org_id = self._org_id(request, view)
        if not org_id:
            # Endpoints without an explicit org scope resolve membership in
            # their service layer; leave those to the service checks.
            return True
        membership = (
            Membership.objects.filter(user_id=request.user.id, organization_id=org_id)
            .only("role")
            .first()
        )
        if membership is None:
            return False
        role = membership.role
        if role in {Membership.Role.OWNER, Membership.Role.ADMIN, Membership.Role.MEMBER}:
            return True
        if role == Membership.Role.VIEWER:
            return False
        if role == Membership.Role.ACCOUNTANT:
            return app_module == "finance"
        if role == Membership.Role.APPROVER:
            return app_module in {"finance", "hr", "procurement"}
        return False
