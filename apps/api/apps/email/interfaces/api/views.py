"""Gmail API views."""

from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.email.infrastructure.dependencies import get_email_service
from apps.email.interfaces.api.serializers import (
    GmailCallbackSerializer,
    GmailDraftSerializer,
    GmailOrgSerializer,
    GmailSendSerializer,
)


def _org(request: Request) -> UUID:
    value = request.query_params.get("organization_id")
    if not value:
        raise ValidationError("organization_id is required.")
    return UUID(value)


class GmailConnectView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GmailOrgSerializer, tags=["email"])
    def post(self, request: Request) -> Response:
        serializer = GmailOrgSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            get_email_service().connect_gmail(
                request.user.id, serializer.validated_data["organization_id"]
            )
        )


class GmailCallbackView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GmailCallbackSerializer, tags=["email"])
    def post(self, request: Request) -> Response:
        serializer = GmailCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            get_email_service().gmail_callback(
                request.user.id, data["organization_id"], data["code"]
            )
        )


class GmailStatusView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["email"])
    def get(self, request: Request) -> Response:
        return Response(get_email_service().status(request.user.id, _org(request)))


class GmailMessageListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["email"])
    def get(self, request: Request) -> Response:
        query = request.query_params.get("q", "")
        return Response(get_email_service().list_messages(request.user.id, _org(request), query))


class GmailMessageDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["email"])
    def get(self, request: Request, message_id: str) -> Response:
        return Response(get_email_service().get_message(request.user.id, _org(request), message_id))


class GmailSendView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GmailSendSerializer, tags=["email"])
    def post(self, request: Request) -> Response:
        serializer = GmailSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        organization_id = data.pop("organization_id")
        return Response(get_email_service().send(request.user.id, organization_id, data))


class GmailAiDraftView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GmailDraftSerializer, tags=["email"])
    def post(self, request: Request) -> Response:
        serializer = GmailDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        organization_id = data.pop("organization_id")
        return Response(get_email_service().ai_draft(request.user.id, organization_id, data))
