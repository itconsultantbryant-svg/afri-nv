"""Export API: turn workspace text into PDF, Word, or PowerPoint files."""

from __future__ import annotations

from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.core.domain.exceptions import PermissionDeniedError, ValidationError
from apps.core.permissions import OrgRolePermission
from apps.exports.application.exporters import render_export
from apps.exports.application.images import render_asset
from apps.organizations.infrastructure.models import Membership
from infrastructure.ai.images import ASPECT_RATIOS, RESOLUTIONS


class ExportSlideSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    bullets = serializers.ListField(
        child=serializers.CharField(max_length=500), required=False, default=list
    )


class ExportSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    title = serializers.CharField(max_length=200)
    content = serializers.CharField(required=False, allow_blank=True, default="")
    format = serializers.ChoiceField(choices=["pdf", "docx", "pptx"], default="pdf")
    slides = ExportSlideSerializer(many=True, required=False)


class ImageExportSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    kind = serializers.ChoiceField(
        choices=["flyer", "postcard", "brochure", "square"], default="flyer"
    )
    title = serializers.CharField(max_length=160)
    subtitle = serializers.CharField(required=False, allow_blank=True, default="", max_length=200)
    body = serializers.CharField(required=False, allow_blank=True, default="", max_length=1200)
    contact = serializers.CharField(required=False, allow_blank=True, default="", max_length=120)
    brand = serializers.CharField(
        required=False, allow_blank=True, default="Novixa AI", max_length=60
    )
    accent = serializers.RegexField(r"^#[0-9a-fA-F]{3,6}$", required=False, default="#4f46e5")


def _require_membership(user_id, organization_id) -> None:
    if not Membership.objects.filter(user_id=user_id, organization_id=organization_id).exists():
        raise PermissionDeniedError("You are not a member of this workspace.")


class AiImageSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    prompt = serializers.CharField(max_length=2000)
    aspect_ratio = serializers.ChoiceField(choices=list(ASPECT_RATIOS), default="1:1")
    resolution = serializers.ChoiceField(choices=list(RESOLUTIONS), default="1K")


class ExportFileView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ExportSerializer, tags=["exports"])
    def post(self, request: Request) -> HttpResponse:
        serializer = ExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        _require_membership(request.user.id, data["organization_id"])
        if not (data.get("content") or "").strip() and not data.get("slides"):
            raise ValidationError("Add some content to export.")

        payload, content_type, extension = render_export(
            data["format"],
            data["title"],
            data.get("content", ""),
            data.get("slides"),
        )
        filename = (slugify(data["title"])[:60] or "novixa-export") + f".{extension}"
        response = HttpResponse(payload, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["Cache-Control"] = "private, no-store"
        return response


class ExportImageView(APIView):
    """Render a flyer/postcard/brochure/square as a PNG in real time."""

    permission_classes = [OrgRolePermission]

    @extend_schema(request=ImageExportSerializer, tags=["exports"])
    def post(self, request: Request) -> HttpResponse:
        serializer = ImageExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        _require_membership(request.user.id, data["organization_id"])
        payload = render_asset(
            kind=data["kind"],
            title=data["title"],
            subtitle=data.get("subtitle", ""),
            body=data.get("body", ""),
            contact=data.get("contact", ""),
            brand=data.get("brand", "Novixa AI"),
            accent=data.get("accent", "#4f46e5"),
        )
        filename = (slugify(data["title"])[:60] or "novixa-asset") + ".png"
        response = HttpResponse(payload, content_type="image/png")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["Cache-Control"] = "private, no-store"
        return response


class ExportAiImageView(APIView):
    """Generate an AI image through OpenRouter (paid image models)."""

    permission_classes = [OrgRolePermission]

    @extend_schema(request=AiImageSerializer, tags=["exports"])
    def post(self, request: Request) -> HttpResponse:
        serializer = AiImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        _require_membership(request.user.id, data["organization_id"])
        from apps.core.domain.exceptions import ServiceUnavailableError
        from infrastructure.ai.images import ImageGenerationError, generate_image

        try:
            result = generate_image(
                data["prompt"],
                aspect_ratio=data["aspect_ratio"],
                resolution=data["resolution"],
            )
        except ImageGenerationError as exc:
            raise ServiceUnavailableError(str(exc)) from exc
        response = HttpResponse(result["content"], content_type=result["content_type"])
        response["Content-Disposition"] = (
            f'attachment; filename="novixa-ai-image-{int(timezone.now().timestamp())}.png"'
        )
        response["Cache-Control"] = "private, no-store"
        return response
