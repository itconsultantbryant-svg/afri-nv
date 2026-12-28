from __future__ import annotations

from django.urls import path

from apps.operations.interfaces.api.views import (
    AssetDetailView,
    AssetListCreateView,
    ContractDetailView,
    ContractListCreateView,
    DepartmentDetailView,
    DepartmentListCreateView,
    LicenseDetailView,
    LicenseListCreateView,
    ObjectiveDetailView,
    ObjectiveListCreateView,
    OperationsSummaryView,
)

app_name = "operations"

urlpatterns = [
    path("", OperationsSummaryView.as_view(), name="overview"),
    path("summary/", OperationsSummaryView.as_view(), name="summary"),
    path("departments/", DepartmentListCreateView.as_view(), name="departments"),
    path(
        "departments/<uuid:record_id>/",
        DepartmentDetailView.as_view(),
        name="department-detail",
    ),
    path("assets/", AssetListCreateView.as_view(), name="assets"),
    path("assets/<uuid:record_id>/", AssetDetailView.as_view(), name="asset-detail"),
    path("licenses/", LicenseListCreateView.as_view(), name="licenses"),
    path("licenses/<uuid:record_id>/", LicenseDetailView.as_view(), name="license-detail"),
    path("contracts/", ContractListCreateView.as_view(), name="contracts"),
    path("contracts/<uuid:record_id>/", ContractDetailView.as_view(), name="contract-detail"),
    path("objectives/", ObjectiveListCreateView.as_view(), name="objectives"),
    path("objectives/<uuid:record_id>/", ObjectiveDetailView.as_view(), name="objective-detail"),
]
