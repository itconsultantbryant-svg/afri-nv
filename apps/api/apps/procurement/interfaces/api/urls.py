from __future__ import annotations

from django.urls import path

from apps.procurement.interfaces.api.views import (
    InventoryDetailView,
    InventoryListCreateView,
    ProcurementSummaryView,
    PurchaseRequestDecisionView,
    PurchaseRequestListCreateView,
    StockMovementListCreateView,
)

app_name = "procurement"

urlpatterns = [
    path("summary/", ProcurementSummaryView.as_view(), name="summary"),
    path("requests/", PurchaseRequestListCreateView.as_view(), name="requests"),
    path(
        "requests/<uuid:request_id>/<str:decision>/",
        PurchaseRequestDecisionView.as_view(),
        name="request-decision",
    ),
    path("inventory/", InventoryListCreateView.as_view(), name="inventory"),
    path("inventory/<uuid:item_id>/", InventoryDetailView.as_view(), name="inventory-detail"),
    path("movements/", StockMovementListCreateView.as_view(), name="movements"),
]
