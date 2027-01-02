from __future__ import annotations

from django.urls import path

from apps.communications.interfaces.api.views import (
    ChannelConfigView,
    ChannelInboundView,
    ChannelListCreateView,
    ChannelMessagesView,
    DirectMessagesView,
    DirectThreadView,
    MarkReadView,
    MessageCreateView,
)

app_name = "communications"

urlpatterns = [
    path("channels/", ChannelListCreateView.as_view(), name="channels"),
    path(
        "channels/<uuid:channel_id>/messages/",
        ChannelMessagesView.as_view(),
        name="channel-messages",
    ),
    path("direct/", DirectMessagesView.as_view(), name="direct-contacts"),
    path(
        "direct/<uuid:user_id>/messages/",
        DirectThreadView.as_view(),
        name="direct-thread",
    ),
    path("messages/", MessageCreateView.as_view(), name="messages"),
    path("read/", MarkReadView.as_view(), name="read"),
    path("channels/<uuid:channel_id>/config/", ChannelConfigView.as_view(), name="channel-config"),
    path(
        "channels/<uuid:channel_id>/inbound/", ChannelInboundView.as_view(), name="channel-inbound"
    ),
]
