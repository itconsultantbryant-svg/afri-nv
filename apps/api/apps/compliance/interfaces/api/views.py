from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.compliance.infrastructure.dependencies import get_compliance_service
from apps.compliance.interfaces.serializers.serializers import (
    ComplianceRecordSerializer,
    ComplianceRecordUpdateSerializer,
    ComplianceRecordWriteSerializer,
)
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


class ComplianceRecordListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["compliance"])
    def get(self, request: Request) -> Response:
        items = get_compliance_service().list_records(
            request.user.id,
            _org(request),
            {
                "category": request.query_params.get("category"),
                "status": request.query_params.get("status"),
                "risk_level": request.query_params.get("risk_level"),
            },
        )
        return Response(ComplianceRecordSerializer(items, many=True).data)

    @extend_schema(request=ComplianceRecordWriteSerializer, tags=["compliance"])
    def post(self, request: Request) -> Response:
        serializer = ComplianceRecordWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_compliance_service().create_record(request.user.id, org_id, data)
        return Response(ComplianceRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class ComplianceRecordDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["compliance"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_compliance_service().get_record(request.user.id, _org(request), record_id)
        return Response(ComplianceRecordSerializer(record).data)

    @extend_schema(request=ComplianceRecordUpdateSerializer, tags=["compliance"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = ComplianceRecordUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_compliance_service().update_record(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(ComplianceRecordSerializer(record).data)

    @extend_schema(tags=["compliance"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_compliance_service().delete_record(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ComplianceSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["compliance"])
    def get(self, request: Request) -> Response:
        return Response(get_compliance_service().summary(request.user.id, _org(request)))
