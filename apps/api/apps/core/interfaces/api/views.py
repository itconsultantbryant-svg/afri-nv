"""Core API views."""

from __future__ import annotations

import hmac

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.infrastructure.dependencies import get_health_service
from apps.core.interfaces.serializers.serializers import HealthCheckSerializer


class HealthCheckView(APIView):
    """GET /api/v1/health/ — public liveness/readiness probe."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    def get(self, request: Request) -> Response:
        service = get_health_service()
        result = service.check()
        serializer = HealthCheckSerializer(
            {
                "status": result.status,
                "version": result.version,
                "timestamp": result.timestamp,
                "checks": result.checks,
            }
        )
        http_status = (
            status.HTTP_200_OK if result.status == "ok" else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return Response(serializer.data, status=http_status)


class CronTriggerView(APIView):
    """GET/POST /api/v1/internal/cron/ — run due scheduled jobs.

    Vercel Cron sends `Authorization: Bearer $CRON_SECRET`. The endpoint is
    closed when CRON_SECRET is not configured so it can never run anonymously.
    """

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    def _authorized(self, request: Request) -> Response | None:
        secret = (getattr(settings, "CRON_SECRET", "") or "").strip()
        if not secret:
            return Response(
                {"detail": "Cron is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        header = request.headers.get("Authorization", "")
        expected = f"Bearer {secret}"
        if not hmac.compare_digest(header.encode(), expected.encode()):
            return Response(
                {"detail": "Invalid cron credentials."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return None

    def _run(self, request: Request) -> Response:
        denied = self._authorized(request)
        if denied is not None:
            return denied
        from apps.core.application.cron import run_scheduled_jobs

        only = (request.query_params.get("job") or "").strip() or None
        return Response(run_scheduled_jobs(only=only))

    @extend_schema(tags=["internal"])
    def get(self, request: Request) -> Response:
        return self._run(request)

    @extend_schema(tags=["internal"])
    def post(self, request: Request) -> Response:
        return self._run(request)
