"""Dashboard API URL routes."""

from __future__ import annotations

from django.urls import path

from apps.dashboard.interfaces.api.views import (
    ActionInsightsView,
    ActivityView,
    NotificationListView,
    NotificationReadAllView,
    NotificationReadView,
    OverviewView,
    UsageView,
)

app_name = "dashboard"

urlpatterns = [
    path("overview/", OverviewView.as_view(), name="overview"),
    # Alias used by the web client
    path("stats/", OverviewView.as_view(), name="stats"),
    path("activity/", ActivityView.as_view(), name="activity"),
    path("usage/", UsageView.as_view(), name="usage"),
    path("insights/", ActionInsightsView.as_view(), name="insights"),
]

notification_urlpatterns = [
    path("", NotificationListView.as_view(), name="list"),
    path("read-all/", NotificationReadAllView.as_view(), name="read-all"),
    path("<uuid:notification_id>/read/", NotificationReadView.as_view(), name="read"),
]
