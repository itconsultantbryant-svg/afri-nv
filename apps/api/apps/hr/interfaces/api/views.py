from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.hr.infrastructure.dependencies import get_hr_service
from apps.hr.interfaces.serializers.serializers import (
    EmployeeSerializer,
    EmployeeUpdateSerializer,
    EmployeeWriteSerializer,
    LeaveDecisionSerializer,
    LeaveRequestSerializer,
    LeaveWriteSerializer,
)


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


class EmployeeListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["hr"])
    def get(self, request: Request) -> Response:
        items = get_hr_service().list_employees(
            request.user.id,
            _org(request),
            {
                "department": request.query_params.get("department"),
                "status": request.query_params.get("status"),
                "search": request.query_params.get("search"),
            },
        )
        return Response(EmployeeSerializer(items, many=True).data)

    @extend_schema(request=EmployeeWriteSerializer, tags=["hr"])
    def post(self, request: Request) -> Response:
        serializer = EmployeeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        employee = get_hr_service().create_employee(request.user.id, org_id, data)
        return Response(EmployeeSerializer(employee).data, status=status.HTTP_201_CREATED)


class EmployeeDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["hr"])
    def get(self, request: Request, employee_id: UUID) -> Response:
        employee = get_hr_service().get_employee(request.user.id, _org(request), employee_id)
        return Response(EmployeeSerializer(employee).data)

    @extend_schema(request=EmployeeUpdateSerializer, tags=["hr"])
    def patch(self, request: Request, employee_id: UUID) -> Response:
        serializer = EmployeeUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        employee = get_hr_service().update_employee(
            request.user.id, _org(request), employee_id, dict(serializer.validated_data)
        )
        return Response(EmployeeSerializer(employee).data)

    @extend_schema(tags=["hr"])
    def delete(self, request: Request, employee_id: UUID) -> Response:
        get_hr_service().delete_employee(request.user.id, _org(request), employee_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LeaveListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["hr"])
    def get(self, request: Request) -> Response:
        items = get_hr_service().list_leave(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status"),
                "employee_id": request.query_params.get("employee_id") or None,
            },
        )
        return Response(LeaveRequestSerializer(items, many=True).data)

    @extend_schema(request=LeaveWriteSerializer, tags=["hr"])
    def post(self, request: Request) -> Response:
        serializer = LeaveWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        leave = get_hr_service().create_leave(request.user.id, org_id, data)
        return Response(LeaveRequestSerializer(leave).data, status=status.HTTP_201_CREATED)


class LeaveDecisionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=LeaveDecisionSerializer, tags=["hr"])
    def post(self, request: Request, leave_id: UUID, decision: str) -> Response:
        serializer = LeaveDecisionSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        leave = get_hr_service().decide_leave(
            request.user.id,
            _org(request),
            leave_id,
            decision == "approve",
            serializer.validated_data.get("notes", ""),
        )
        return Response(LeaveRequestSerializer(leave).data)


class HrSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["hr"])
    def get(self, request: Request) -> Response:
        return Response(get_hr_service().summary(request.user.id, _org(request)))
