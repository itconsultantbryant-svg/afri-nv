"""Gmail API routes."""

from __future__ import annotations

from django.urls import path

from apps.email.interfaces.api.views import (
    GmailAiDraftView,
    GmailCallbackView,
    GmailConnectView,
    GmailMessageDetailView,
    GmailMessageListView,
    GmailSendView,
    GmailStatusView,
)

app_name = "email"

urlpatterns = [
    path("gmail/connect/", GmailConnectView.as_view(), name="gmail-connect"),
    path("gmail/callback/", GmailCallbackView.as_view(), name="gmail-callback"),
    path("gmail/status/", GmailStatusView.as_view(), name="gmail-status"),
    path("gmail/messages/", GmailMessageListView.as_view(), name="gmail-messages"),
    path(
        "gmail/messages/<str:message_id>/",
        GmailMessageDetailView.as_view(),
        name="gmail-message",
    ),
    path("gmail/send/", GmailSendView.as_view(), name="gmail-send"),
    path("gmail/ai-draft/", GmailAiDraftView.as_view(), name="gmail-ai-draft"),
]
