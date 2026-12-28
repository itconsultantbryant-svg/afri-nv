from __future__ import annotations

from django.urls import path

from apps.approvals.interfaces.api.views import (
    ApprovalCenterDecisionView,
    ApprovalCenterListView,
    ApprovalCenterSummaryView,
)

app_name = "approvals"

urlpatterns = [
    path("", ApprovalCenterListView.as_view(), name="list"),
    path("summary/", ApprovalCenterSummaryView.as_view(), name="summary"),
    path(
        "<str:source>/<uuid:record_id>/decide/",
        ApprovalCenterDecisionView.as_view(),
        name="decide",
    ),
]
