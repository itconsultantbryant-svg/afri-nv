"""Multi-agent composite reporting tests."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.agents.infrastructure.dependencies import get_agent_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.reports.infrastructure.models import Report


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.integration
def test_composite_report_persists_real_metrics_and_falls_back_on_ai_error(monkeypatch) -> None:
    from apps.crm.infrastructure.models import Company
    from apps.finance.infrastructure.models import Expense, Income
    from apps.projects.infrastructure.models import Project, ProjectTask

    user, org = _tenant("composite@novixa.ai", "composite-org")
    today = timezone.now().date()
    Income.objects.create(
        organization_id=org.id,
        reference="INC-COMP-1",
        category="sales",
        amount="1200.00",
        received_on=today - timedelta(days=2),
        status=Income.Status.APPROVED,
    )
    Expense.objects.create(
        organization_id=org.id,
        reference="EXP-COMP-1",
        category="rent",
        amount="300.00",
        paid_on=today - timedelta(days=1),
        status=Expense.Status.APPROVED,
    )
    Company.objects.create(organization_id=org.id, name="Composite Client Ltd")
    project = Project.objects.create(
        organization_id=org.id, name="Composite Delivery", budget_amount="5000.00"
    )
    ProjectTask.objects.create(
        organization_id=org.id, project=project, title="Finish report", status="todo"
    )

    # Provider returns a rate-limit notice; answer must still carry real figures.
    monkeypatch.setattr(
        "infrastructure.ai.llm.complete",
        lambda *args, **kwargs: "[ai-rate-limited] daily limit reached",
    )
    service = get_agent_service()
    result = service.command(user.id, org.id, "Give me a monthly performance report", mode="create")
    answer = result["output"] if "output" in result else result.get("answer", "")
    assert "1200.0" in answer
    assert "300.0" in answer
    assert "Finance (AI Finance Officer)" in answer
    assert "Sales (AI Sales Executive)" in answer
    assert "Operations (AI Operations Manager)" in answer
    assert "People (AI HR Officer)" in answer
    report = Report.objects.filter(organization_id=org.id).first()
    assert report is not None
    assert result["metadata"].get("report_id") == str(report.id)
    # Fan-out composite reports require human approval before publication.
    assert report.approval_status == Report.ApprovalStatus.PENDING_APPROVAL
    assert report.published_at is None
    content = report.content or {}
    metrics = content.get("metrics") or {}
    assert metrics["finance"]["income"] == 1200.0
    assert metrics["finance"]["expenses"] == 300.0
    assert metrics["crm"]["companies"] == 1
    assert metrics["projects"]["open_tasks"] == 1
    assert content.get("fan_out") is True
    assert isinstance(content.get("contributors"), list)


@pytest.mark.django_db
@pytest.mark.integration
def test_composite_report_ask_mode_is_ephemeral(monkeypatch) -> None:
    user, org = _tenant("composite-ask@novixa.ai", "composite-ask-org")
    monkeypatch.setattr(
        "infrastructure.ai.llm.complete",
        lambda *args, **kwargs: "## Summary\n- Grounded narrative from real metrics.",
    )
    service = get_agent_service()
    result = service.command(user.id, org.id, "Monthly performance report please", mode="ask")
    assert "Grounded narrative" in (result.get("output") or result.get("answer") or "")
    assert Report.objects.filter(organization_id=org.id).count() == 0


@pytest.mark.django_db
@pytest.mark.integration
def test_composite_report_requires_manager_publish(monkeypatch) -> None:
    from apps.accounts.infrastructure.models import User
    from apps.reports.infrastructure.dependencies import get_report_service

    owner, org = _tenant("publish-owner@novixa.ai", "publish-owner-org")
    viewer, _ = get_auth_service().register(
        RegisterUserDTO(email="publish-viewer@novixa.ai", password="securepass123")
    )
    # add viewer as member
    from apps.organizations.infrastructure.models import Membership, Organization

    Membership.objects.create(
        organization=Organization.objects.get(pk=org.id),
        user=User.objects.get(pk=viewer.id),
        role="member",
    )

    monkeypatch.setattr(
        "infrastructure.ai.llm.complete",
        lambda *args, **kwargs: "[ai-rate-limited] daily limit reached",
    )
    service = get_agent_service()
    result = service.command(owner.id, org.id, "Monthly performance report", mode="create")
    report_id = result["metadata"]["report_id"]

    rs = get_report_service()
    # Viewer cannot publish.
    from uuid import UUID

    from apps.core.domain.exceptions import PermissionDeniedError

    with pytest.raises(PermissionDeniedError):
        rs.publish_report(viewer.id, UUID(report_id), approve=True)

    published = rs.publish_report(owner.id, UUID(report_id), approve=True)
    assert published.approval_status == "approved"
    assert published.published_at is not None
