from __future__ import annotations

from uuid import UUID

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.infrastructure.dependencies import get_analytics_service
from apps.analytics.interfaces.serializers.serializers import PublicEventCreateSerializer
from apps.analytics.models import PublicEvent
from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission

_BLOCKED_METADATA_KEYS = ("email", "phone", "name", "token", "reference", "message")


def _require_org(request: Request) -> UUID:
    org_id = request.query_params.get("organization_id")
    if not org_id:
        raise ValidationError("organization_id is required.")
    return UUID(org_id)


class PublicEventCreateView(APIView):
    """Anonymous first-party event capture from the public website."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(request=PublicEventCreateSerializer, tags=["analytics"])
    def post(self, request: Request) -> Response:
        if not getattr(settings, "PUBLIC_ANALYTICS_ENABLED", True):
            return Response(status=status.HTTP_204_NO_CONTENT)

        payload = request.data
        if isinstance(payload, dict) and isinstance(payload.get("events"), list):
            payload = payload["events"][:50]
        elif isinstance(payload, list):
            payload = payload[:50]
        else:
            payload = [payload]

        serializer = PublicEventCreateSerializer(data=payload, many=True)
        serializer.is_valid(raise_exception=True)
        events = []
        for data in serializer.validated_data:
            metadata = {
                str(key)[:40]: value
                for key, value in (data.get("metadata") or {}).items()
                if not any(blocked in str(key).lower() for blocked in _BLOCKED_METADATA_KEYS)
            }
            events.append(
                PublicEvent(
                    name=data["name"],
                    path=(data.get("path") or "")[:255],
                    plan_code=(data.get("plan_code") or "")[:64],
                    session_id=(data.get("session_id") or "")[:64],
                    referrer_host=(data.get("referrer_host") or "")[:255],
                    metadata=metadata,
                )
            )
        if events:
            PublicEvent.objects.bulk_create(events)
        return Response({"ok": True, "count": len(events)}, status=status.HTTP_202_ACCEPTED)


class OverviewView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().overview(request.user.id, _require_org(request)))


class RevenueView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(
            get_analytics_service().revenue_series(request.user.id, _require_org(request))
        )


class MrrView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().mrr(request.user.id, _require_org(request)))


class ArrView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().arr(request.user.id, _require_org(request)))


class RetentionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().retention(request.user.id, _require_org(request)))


class ChurnView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().churn(request.user.id, _require_org(request)))


class AiUsageView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().ai_usage(request.user.id, _require_org(request)))


class PerformanceView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(get_analytics_service().performance(request.user.id, _require_org(request)))


class SatisfactionView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["analytics"])
    def get(self, request: Request) -> Response:
        return Response(
            get_analytics_service().satisfaction(request.user.id, _require_org(request))
        )
