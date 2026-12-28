from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.approvals.infrastructure.dependencies import get_approval_center_service
from apps.approvals.interfaces.api.serializers import ApprovalDecisionSerializer
from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission


def _org(request: Request) -> UUID:
    value = request.query_params.get("organization_id")
    if not value and hasattr(request.data, "get"):
        value = request.data.get("organization_id")
    if not value:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


class ApprovalCenterListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["approvals"])
    def get(self, request: Request) -> Response:
        items = get_approval_center_service().list_items(
            request.user.id,
            _org(request),
            status=request.query_params.get("status") or None,
            source=request.query_params.get("source") or None,
        )
        return Response(items)


class ApprovalCenterSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["approvals"])
    def get(self, request: Request) -> Response:
        return Response(get_approval_center_service().summary(request.user.id, _org(request)))


class ApprovalCenterDecisionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ApprovalDecisionSerializer, tags=["approvals"])
    def post(self, request: Request, source: str, record_id: UUID) -> Response:
        serializer = ApprovalDecisionSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        item = get_approval_center_service().decide(
            request.user.id,
            _org(request),
            source,
            record_id,
            approve=decision == "approve",
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(item, status=status.HTTP_200_OK)
