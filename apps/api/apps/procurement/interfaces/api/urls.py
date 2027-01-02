from __future__ import annotations

from django.urls import path

from apps.procurement.interfaces.api.views import (
    GoodsReceiptListView,
    InventoryDetailView,
    InventoryListCreateView,
    ProcurementSummaryView,
    PurchaseOrderCancelView,
    PurchaseOrderListCreateView,
    PurchaseOrderReceiveView,
    PurchaseRequestDecisionView,
    PurchaseRequestListCreateView,
    RFQCompareView,
    RFQListCreateView,
    RFQQuoteCreateView,
    RFQQuoteSelectView,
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
    path("orders/", PurchaseOrderListCreateView.as_view(), name="orders"),
    path(
        "orders/<uuid:order_id>/receive/",
        PurchaseOrderReceiveView.as_view(),
        name="order-receive",
    ),
    path(
        "orders/<uuid:order_id>/cancel/",
        PurchaseOrderCancelView.as_view(),
        name="order-cancel",
    ),
    path("receipts/", GoodsReceiptListView.as_view(), name="receipts"),
    path("inventory/", InventoryListCreateView.as_view(), name="inventory"),
    path("inventory/<uuid:item_id>/", InventoryDetailView.as_view(), name="inventory-detail"),
    path("movements/", StockMovementListCreateView.as_view(), name="movements"),
    path("rfqs/", RFQListCreateView.as_view(), name="rfqs"),
    path("rfqs/<uuid:rfq_id>/quotes/", RFQQuoteCreateView.as_view(), name="rfq-quotes"),
    path(
        "rfqs/<uuid:rfq_id>/quotes/<uuid:quote_id>/select/",
        RFQQuoteSelectView.as_view(),
        name="rfq-quote-select",
    ),
    path("rfqs/<uuid:rfq_id>/compare/", RFQCompareView.as_view(), name="rfq-compare"),
]
