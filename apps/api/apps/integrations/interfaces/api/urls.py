from __future__ import annotations

from django.urls import path

from apps.integrations.interfaces.api.views import (
    IntegrationCatalogView,
    IntegrationConnectionListView,
    IntegrationConnectView,
    IntegrationDisconnectView,
    IntegrationEventListView,
    IntegrationTestView,
)

app_name = "integrations"

urlpatterns = [
    path("catalog/", IntegrationCatalogView.as_view(), name="catalog"),
    path("connections/", IntegrationConnectionListView.as_view(), name="connections"),
    path("connections/connect/", IntegrationConnectView.as_view(), name="connect"),
    path("connections/<str:provider>/test/", IntegrationTestView.as_view(), name="test"),
    path(
        "connections/<str:provider>/disconnect/",
        IntegrationDisconnectView.as_view(),
        name="disconnect",
    ),
    path("events/", IntegrationEventListView.as_view(), name="events"),
]
