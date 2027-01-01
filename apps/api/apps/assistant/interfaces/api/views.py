"""Assistant API views."""

from __future__ import annotations

from uuid import UUID

from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assistant.application.dto import (
    CreateConversationDTO,
    SendMessageDTO,
    UpdateConversationDTO,
)
from apps.assistant.domain.exceptions import EmptyMessageError
from apps.assistant.infrastructure.dependencies import get_assistant_service
from apps.assistant.interfaces.serializers.serializers import (
    ConversationSerializer,
    CreateConversationSerializer,
    MessageSerializer,
    SendMessageSerializer,
    UpdateConversationSerializer,
    UploadResultSerializer,
)
from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission


class ModelInfoView(APIView):
    """Expose the active chat model and the OpenRouter catalog.

    Public and read-only: it never returns API keys, only whether a provider is
    configured and which model Novixa will run.
    """

    permission_classes = [AllowAny]

    @extend_schema(tags=["assistant"])
    def get(self, request: Request) -> Response:
        from infrastructure.ai.catalog import model_info
        from infrastructure.ai.client import resolve_chat_config

        config = resolve_chat_config()
        return Response(
            model_info(
                configured=config.configured,
                provider=config.provider,
                model_id=config.model,
            )
        )


class ConversationListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["assistant"])
    def get(self, request: Request) -> Response:
        org_id = request.query_params.get("organization_id")
        if not org_id:
            raise ValidationError("organization_id is required.")
        service = get_assistant_service()
        items = service.list_conversations(request.user.id, UUID(org_id))
        return Response(ConversationSerializer(items, many=True).data)

    @extend_schema(request=CreateConversationSerializer, tags=["assistant"])
    def post(self, request: Request) -> Response:
        serializer = CreateConversationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_assistant_service()
        conversation = service.create_conversation(
            request.user.id,
            CreateConversationDTO(
                organization_id=data["organization_id"],
                title=data.get("title") or "New conversation",
            ),
        )
        return Response(
            ConversationSerializer(conversation).data,
            status=status.HTTP_201_CREATED,
        )


class ConversationDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["assistant"])
    def get(self, request: Request, conversation_id: UUID) -> Response:
        service = get_assistant_service()
        conversation = service.get_conversation(request.user.id, conversation_id)
        return Response(ConversationSerializer(conversation).data)

    @extend_schema(request=UpdateConversationSerializer, tags=["assistant"])
    def patch(self, request: Request, conversation_id: UUID) -> Response:
        serializer = UpdateConversationSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        service = get_assistant_service()
        conversation = service.update_conversation(
            request.user.id,
            conversation_id,
            UpdateConversationDTO(**serializer.validated_data),
        )
        return Response(ConversationSerializer(conversation).data)

    @extend_schema(tags=["assistant"])
    def delete(self, request: Request, conversation_id: UUID) -> Response:
        service = get_assistant_service()
        service.delete_conversation(request.user.id, conversation_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MessageListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["assistant"])
    def get(self, request: Request, conversation_id: UUID) -> Response:
        service = get_assistant_service()
        messages = service.list_messages(request.user.id, conversation_id)
        return Response(MessageSerializer(messages, many=True).data)

    @extend_schema(request=SendMessageSerializer, tags=["assistant"])
    def post(self, request: Request, conversation_id: UUID) -> Response:
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_assistant_service()
        result = service.send_message(
            request.user.id,
            conversation_id,
            SendMessageDTO(
                content=data["content"],
                content_type=data.get("content_type", "markdown"),
                attachments=data.get("attachments") or [],
            ),
        )
        return Response(
            {
                "user_message": MessageSerializer(result.user_message).data,
                "assistant_message": MessageSerializer(result.assistant_message).data,
                "conversation": (
                    ConversationSerializer(result.conversation).data
                    if result.conversation
                    else None
                ),
            },
            status=status.HTTP_201_CREATED,
        )


class MessageStreamView(APIView):
    """Non-streaming fallback — returns the full reply like POST messages/."""

    permission_classes = [OrgRolePermission]

    @extend_schema(request=SendMessageSerializer, tags=["assistant"])
    def post(self, request: Request, conversation_id: UUID) -> Response:
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_assistant_service()
        result = service.send_message(
            request.user.id,
            conversation_id,
            SendMessageDTO(
                content=data["content"],
                content_type=data.get("content_type", "markdown"),
                attachments=data.get("attachments") or [],
            ),
        )
        return Response(
            {
                "user_message": MessageSerializer(result.user_message).data,
                "assistant_message": MessageSerializer(result.assistant_message).data,
                "streamed": False,
            },
            status=status.HTTP_201_CREATED,
        )


class VoiceTranscribeView(APIView):
    """Record → text. Accepts a multipart audio recording plus organization_id."""

    permission_classes = [OrgRolePermission]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["assistant"])
    def post(self, request: Request) -> Response:
        org_id = request.data.get("organization_id") or request.query_params.get("organization_id")
        if not org_id:
            raise ValidationError("organization_id is required.")
        uploaded = request.FILES.get("audio") or request.FILES.get("file")
        if uploaded is None:
            raise EmptyMessageError("audio is required.")
        data = uploaded.read()
        if len(data) > 25 * 1024 * 1024:
            raise ValidationError("Recording is too large (max 25 MB).")
        name = getattr(uploaded, "name", "") or ""
        content_type = getattr(uploaded, "content_type", "") or ""
        if content_type.startswith("audio/"):
            fmt = content_type.split("/", 1)[1]
        elif "." in name:
            fmt = name.rsplit(".", 1)[-1]
        else:
            fmt = "webm"
        result = get_assistant_service().transcribe_voice(
            request.user.id, UUID(str(org_id)), data, fmt
        )
        return Response(result)


class VoiceSpeakView(APIView):
    """Text → speech audio (mp3) for listening to assistant replies."""

    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["assistant"])
    def post(self, request: Request) -> HttpResponse:
        org_id = request.data.get("organization_id") or request.query_params.get("organization_id")
        if not org_id:
            raise ValidationError("organization_id is required.")
        text = (request.data.get("text") or "").strip()
        if not text:
            raise EmptyMessageError("text is required.")
        audio = get_assistant_service().synthesize_voice(
            request.user.id, UUID(str(org_id)), text[:4000]
        )
        response = HttpResponse(audio, content_type="audio/mpeg")
        response["Content-Length"] = str(len(audio))
        return response


class UploadView(APIView):
    permission_classes = [OrgRolePermission]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(tags=["assistant"])
    def post(self, request: Request) -> Response:
        uploaded = request.FILES.get("file")
        if uploaded is None:
            raise EmptyMessageError("file is required.")
        service = get_assistant_service()
        result = service.upload(request.user.id, uploaded)
        return Response(UploadResultSerializer(result).data, status=status.HTTP_201_CREATED)
