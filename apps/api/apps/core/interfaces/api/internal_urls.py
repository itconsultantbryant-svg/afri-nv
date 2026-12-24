"""Internal API routes (scheduler callbacks, not for end users)."""

from __future__ import annotations

from django.urls import path

from apps.core.interfaces.api.views import CronTriggerView

urlpatterns = [
    path("cron/", CronTriggerView.as_view(), name="cron"),
]
