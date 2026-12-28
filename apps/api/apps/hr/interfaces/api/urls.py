from __future__ import annotations

from django.urls import path

from apps.hr.interfaces.api.views import (
    EmployeeDetailView,
    EmployeeListCreateView,
    HrSummaryView,
    LeaveDecisionView,
    LeaveListCreateView,
)

app_name = "hr"

urlpatterns = [
    path("summary/", HrSummaryView.as_view(), name="summary"),
    path("employees/", EmployeeListCreateView.as_view(), name="employees"),
    path("employees/<uuid:employee_id>/", EmployeeDetailView.as_view(), name="employee-detail"),
    path("leave/", LeaveListCreateView.as_view(), name="leave"),
    path(
        "leave/<uuid:leave_id>/<str:decision>/", LeaveDecisionView.as_view(), name="leave-decision"
    ),
]
