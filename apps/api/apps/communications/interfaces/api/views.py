from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.communications.infrastructure.dependencies import get_communications_service
from apps.communications.interfaces.serializers.serializers import (
    ChannelConfigSerializer,
    ChannelSummarySerializer,
    ChannelWriteSerializer,
    ContactSerializer,
    InboundMessageSerializer,
    MarkReadSerializer,
    MessageSerializer,
    MessageWriteSerializer,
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


class ChannelListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["communications"])
    def get(self, request: Request) -> Response:
        items = get_communications_service().list_channels(request.user.id, _org(request))
        return Response(ChannelSummarySerializer(items, many=True).data)

    @extend_schema(request=ChannelWriteSerializer, tags=["communications"])
    def post(self, request: Request) -> Response:
        serializer = ChannelWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        channel = get_communications_service().create_channel(request.user.id, org_id, data)
        summary = {"channel": channel, "unread_count": 0, "last_message": None}
        return Response(ChannelSummarySerializer(summary).data, status=status.HTTP_201_CREATED)


class ChannelMessagesView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["communications"])
    def get(self, request: Request, channel_id: UUID) -> Response:
        items = get_communications_service().list_channel_messages(
            request.user.id, _org(request), channel_id
        )
        return Response(MessageSerializer(items, many=True).data)


class DirectMessagesView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["communications"])
    def get(self, request: Request) -> Response:
        """Org members you can message, with last exchange + unread counts."""
        items = get_communications_service().list_contacts(request.user.id, _org(request))
        return Response(ContactSerializer(items, many=True).data)


class DirectThreadView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["communications"])
    def get(self, request: Request, user_id: UUID) -> Response:
        items = get_communications_service().list_dm_messages(
            request.user.id, _org(request), user_id
        )
        return Response(MessageSerializer(items, many=True).data)


class MessageCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=MessageWriteSerializer, tags=["communications"])
    def post(self, request: Request) -> Response:
        serializer = MessageWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        message = get_communications_service().send_message(
            request.user.id,
            org_id,
            body=data.get("body", ""),
            channel_id=data.get("channel_id"),
            recipient_id=data.get("recipient_id"),
            attachments=data.get("attachments") or [],
        )
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class MarkReadView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=MarkReadSerializer, tags=["communications"])
    def post(self, request: Request) -> Response:
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        marked = get_communications_service().mark_read(
            request.user.id,
            org_id,
            channel_id=data.get("channel_id"),
            user_id=data.get("user_id"),
        )
        return Response({"marked_read": marked})


class ChannelConfigView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ChannelConfigSerializer, tags=["communications"])
    def patch(self, request: Request, channel_id: UUID) -> Response:
        serializer = ChannelConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        channel = get_communications_service().configure_channel(
            request.user.id, _org(request), channel_id, dict(serializer.validated_data)
        )
        return Response(
            ChannelSummarySerializer(
                {"channel": channel, "unread_count": 0, "last_message": None}
            ).data
        )


class ChannelInboundView(APIView):
    """Provider webhook ingestion (email/SMS). Protected by per-channel secret."""

    authentication_classes: list = []
    permission_classes: list = []

    @extend_schema(request=InboundMessageSerializer, tags=["communications"])
    def post(self, request: Request, channel_id: UUID) -> Response:
        serializer = InboundMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        msg = get_communications_service().ingest_inbound(
            channel_id=channel_id,
            secret=data.get("secret", ""),
            sender=data.get("sender", ""),
            body=data.get("body", ""),
            source=data.get("source", "webhook"),
            external_id=data.get("external_id", ""),
            attachments=data.get("attachments") or [],
        )
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)
