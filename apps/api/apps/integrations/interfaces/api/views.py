from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.integrations.infrastructure.dependencies import get_integrations_service
from apps.integrations.interfaces.serializers.serializers import (
    IntegrationConnectSerializer,
    IntegrationEventSerializer,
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


class IntegrationCatalogView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["integrations"])
    def get(self, request: Request) -> Response:
        return Response(get_integrations_service().catalog(request.user.id, _org(request)))


class IntegrationConnectionListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["integrations"])
    def get(self, request: Request) -> Response:
        return Response(get_integrations_service().list_connections(request.user.id, _org(request)))


class IntegrationConnectView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=IntegrationConnectSerializer, tags=["integrations"])
    def post(self, request: Request) -> Response:
        serializer = IntegrationConnectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        connection = get_integrations_service().connect(
            request.user.id, org_id, data.pop("provider"), data
        )
        return Response(connection, status=status.HTTP_201_CREATED)


class IntegrationTestView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["integrations"])
    def post(self, request: Request, provider: str) -> Response:
        return Response(
            get_integrations_service().test_connection(request.user.id, _org(request), provider)
        )


class IntegrationDisconnectView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["integrations"])
    def post(self, request: Request, provider: str) -> Response:
        return Response(
            get_integrations_service().disconnect(request.user.id, _org(request), provider)
        )


class IntegrationEventListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(
        request=None, responses=IntegrationEventSerializer(many=True), tags=["integrations"]
    )
    def get(self, request: Request) -> Response:
        events = get_integrations_service().events(
            request.user.id, _org(request), request.query_params.get("provider")
        )
        return Response(IntegrationEventSerializer(events, many=True).data)
