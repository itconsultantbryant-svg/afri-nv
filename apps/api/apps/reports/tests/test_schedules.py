"""Report schedule runner tests."""

from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.dashboard.infrastructure.models import Notification
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.reports.infrastructure.dependencies import get_report_service
from apps.reports.infrastructure.models import Report, ReportSchedule


@pytest.mark.django_db
@pytest.mark.unit
def test_due_report_schedule_generates_once() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="schedule@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Schedule Org", slug="schedule-org")
    )
    schedule = ReportSchedule.objects.create(
        organization_id=org.id,
        report_type=Report.Type.SALES,
        period=ReportSchedule.Period.DAILY,
    )
    service = get_report_service()

    first = service.run_due_schedules()
    assert first["generated"] == 1
    schedule.refresh_from_db()
    assert schedule.last_run_at is not None
    report = Report.objects.get(organization_id=org.id)
    assert report.type == Report.Type.SALES
    assert report.status == Report.Status.READY
    assert report.period_start == report.period_end
    assert Notification.objects.filter(
        user_id=user.id, organization_id=org.id, link="/reports"
    ).exists()

    second = service.run_due_schedules()
    assert second["generated"] == 0
    assert Report.objects.filter(organization_id=org.id).count() == 1
