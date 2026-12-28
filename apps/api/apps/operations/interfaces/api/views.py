from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.operations.infrastructure.dependencies import get_operations_service
from apps.operations.interfaces.serializers.serializers import (
    AssetSerializer,
    AssetUpdateSerializer,
    AssetWriteSerializer,
    ContractSerializer,
    ContractUpdateSerializer,
    ContractWriteSerializer,
    DepartmentSerializer,
    DepartmentUpdateSerializer,
    DepartmentWriteSerializer,
    LicenseSerializer,
    LicenseUpdateSerializer,
    LicenseWriteSerializer,
    ObjectiveSerializer,
    ObjectiveUpdateSerializer,
    ObjectiveWriteSerializer,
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


class OperationsSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        return Response(get_operations_service().summary(request.user.id, _org(request)))


class DepartmentListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        items = get_operations_service().list_departments(
            request.user.id,
            _org(request),
            {"status": request.query_params.get("status") or None},
        )
        return Response(DepartmentSerializer(items, many=True).data)

    @extend_schema(request=DepartmentWriteSerializer, tags=["operations"])
    def post(self, request: Request) -> Response:
        serializer = DepartmentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_operations_service().create_department(request.user.id, org_id, data)
        return Response(DepartmentSerializer(record).data, status=status.HTTP_201_CREATED)


class DepartmentDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_operations_service().get_department(request.user.id, _org(request), record_id)
        return Response(DepartmentSerializer(record).data)

    @extend_schema(request=DepartmentUpdateSerializer, tags=["operations"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = DepartmentUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_operations_service().update_department(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(DepartmentSerializer(record).data)

    @extend_schema(tags=["operations"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_operations_service().delete_department(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssetListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        items = get_operations_service().list_assets(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status") or None,
                "category": request.query_params.get("category") or None,
            },
        )
        return Response(AssetSerializer(items, many=True).data)

    @extend_schema(request=AssetWriteSerializer, tags=["operations"])
    def post(self, request: Request) -> Response:
        serializer = AssetWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_operations_service().create_asset(request.user.id, org_id, data)
        return Response(AssetSerializer(record).data, status=status.HTTP_201_CREATED)


class AssetDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_operations_service().get_asset(request.user.id, _org(request), record_id)
        return Response(AssetSerializer(record).data)

    @extend_schema(request=AssetUpdateSerializer, tags=["operations"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = AssetUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_operations_service().update_asset(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(AssetSerializer(record).data)

    @extend_schema(tags=["operations"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_operations_service().delete_asset(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LicenseListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        items = get_operations_service().list_licenses(
            request.user.id,
            _org(request),
            {"status": request.query_params.get("status") or None},
        )
        return Response(LicenseSerializer(items, many=True).data)

    @extend_schema(request=LicenseWriteSerializer, tags=["operations"])
    def post(self, request: Request) -> Response:
        serializer = LicenseWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_operations_service().create_license(request.user.id, org_id, data)
        return Response(LicenseSerializer(record).data, status=status.HTTP_201_CREATED)


class LicenseDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_operations_service().get_license(request.user.id, _org(request), record_id)
        return Response(LicenseSerializer(record).data)

    @extend_schema(request=LicenseUpdateSerializer, tags=["operations"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = LicenseUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_operations_service().update_license(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(LicenseSerializer(record).data)

    @extend_schema(tags=["operations"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_operations_service().delete_license(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContractListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        items = get_operations_service().list_contracts(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status") or None,
                "contract_type": request.query_params.get("contract_type") or None,
            },
        )
        return Response(ContractSerializer(items, many=True).data)

    @extend_schema(request=ContractWriteSerializer, tags=["operations"])
    def post(self, request: Request) -> Response:
        serializer = ContractWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_operations_service().create_contract(request.user.id, org_id, data)
        return Response(ContractSerializer(record).data, status=status.HTTP_201_CREATED)


class ContractDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_operations_service().get_contract(request.user.id, _org(request), record_id)
        return Response(ContractSerializer(record).data)

    @extend_schema(request=ContractUpdateSerializer, tags=["operations"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = ContractUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_operations_service().update_contract(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(ContractSerializer(record).data)

    @extend_schema(tags=["operations"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_operations_service().delete_contract(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ObjectiveListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request) -> Response:
        items = get_operations_service().list_objectives(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status") or None,
                "department": request.query_params.get("department") or None,
            },
        )
        return Response(ObjectiveSerializer(items, many=True).data)

    @extend_schema(request=ObjectiveWriteSerializer, tags=["operations"])
    def post(self, request: Request) -> Response:
        serializer = ObjectiveWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        record = get_operations_service().create_objective(request.user.id, org_id, data)
        return Response(ObjectiveSerializer(record).data, status=status.HTTP_201_CREATED)


class ObjectiveDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["operations"])
    def get(self, request: Request, record_id: UUID) -> Response:
        record = get_operations_service().get_objective(request.user.id, _org(request), record_id)
        return Response(ObjectiveSerializer(record).data)

    @extend_schema(request=ObjectiveUpdateSerializer, tags=["operations"])
    def patch(self, request: Request, record_id: UUID) -> Response:
        serializer = ObjectiveUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        record = get_operations_service().update_objective(
            request.user.id, _org(request), record_id, dict(serializer.validated_data)
        )
        return Response(ObjectiveSerializer(record).data)

    @extend_schema(tags=["operations"])
    def delete(self, request: Request, record_id: UUID) -> Response:
        get_operations_service().delete_objective(request.user.id, _org(request), record_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
