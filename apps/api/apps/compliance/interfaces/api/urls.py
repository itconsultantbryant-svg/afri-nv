from __future__ import annotations

from django.urls import path

from apps.compliance.interfaces.api.views import (
    ComplianceRecordDetailView,
    ComplianceRecordListCreateView,
    ComplianceSummaryView,
)

app_name = "compliance"

urlpatterns = [
    path("summary/", ComplianceSummaryView.as_view(), name="summary"),
    path("records/", ComplianceRecordListCreateView.as_view(), name="records"),
    path("records/<uuid:record_id>/", ComplianceRecordDetailView.as_view(), name="record-detail"),
]
