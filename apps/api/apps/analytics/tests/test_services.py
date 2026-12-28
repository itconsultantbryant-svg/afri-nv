from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.analytics.infrastructure.dependencies import get_analytics_service
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.unit
def test_analytics_overview() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="analytics@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Analytics Org", slug="analytics-org")
    )
    get_billing_service().checkout(user.id, org.id, "solo")
    overview = get_analytics_service().overview(user.id, org.id)
    assert "mrr" in overview
    assert overview["mrr"] >= 0
    assert "churn_rate" in overview


@pytest.mark.django_db
@pytest.mark.unit
def test_analytics_reports_honest_empty_states_and_real_csat() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="analytics-honest@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Honest Analytics", slug="honest-analytics")
    )
    svc = get_analytics_service()

    overview = svc.overview(user.id, org.id)
    assert overview["mrr"] == 0
    assert overview["churn_rate"] == 0.0
    assert overview["churn_available"] is False
    assert overview["csat"] is None
    assert overview["paid_invoice_count"] == 0

    retention = svc.retention(user.id, org.id)
    assert retention["available"] is False
    assert retention["cohorts"] == []
    assert retention["retention_rate"] == 0.0

    performance = svc.performance(user.id, org.id)
    assert performance["avg_latency_ms"] is None
    assert performance["latency_available"] is False
    assert performance["automation_success_rate"] is None
    assert performance["automation_runs"] == 0

    satisfaction = svc.satisfaction(user.id, org.id)
    assert satisfaction["csat"] is None
    assert satisfaction["nps"] is None
    assert satisfaction["available"] is False
    assert satisfaction["sample_size"] == 0

    series = svc.revenue_series(user.id, org.id)
    assert len(series) == 12
    assert all(point["amount_cents"] == 0 for point in series)

    # Real rated feedback produces a real CSAT.
    from apps.crm.infrastructure.models import ClientFeedback
    from apps.organizations.infrastructure.models import Organization

    org_model = Organization.objects.get(pk=org.id)
    ClientFeedback.objects.create(
        organization=org_model, rating=5, comment="Great service", source="manual"
    )
    ClientFeedback.objects.create(
        organization=org_model, rating=4, comment="Good service", source="manual"
    )
    after = svc.satisfaction(user.id, org.id)
    assert after["available"] is True
    assert after["sample_size"] == 2
    assert after["csat"] == 4.5
    assert after["nps"] is None
    assert svc.overview(user.id, org.id)["csat"] == 4.5
