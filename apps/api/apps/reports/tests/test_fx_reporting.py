from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.finance.infrastructure.models import ExchangeRate, Income
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Organization
from apps.reports.infrastructure.dependencies import get_report_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
def test_finance_report_marks_missing_fx_rates_honestly() -> None:
    user, org = _tenant("fx@novixa.ai", "fx-org")
    Organization.objects.filter(pk=org.id).update(base_currency="USD")
    Income.objects.create(
        organization_id=org.id,
        reference="INC-1",
        category="Sales",
        amount=Decimal("100.00"),
        currency="LRD",
        received_on=date(2027, 1, 1),
        status=Income.Status.APPROVED,
    )
    service = get_report_service()
    report = service.generate(
        user.id,
        org.id,
        report_type="financial",
        title="FX",
        period_start=date(2027, 1, 1),
        period_end=date(2027, 1, 31),
    )
    finance = (report.content or {}).get("metrics", {}).get("finance", {})
    assert finance["base_currency"] == "USD"
    assert finance["income"] is None  # cannot convert without rate
    assert finance["fx"]["converted"] is False
    assert "LRD" in finance["fx"]["missing_currencies"]

    ExchangeRate.objects.create(
        organization_id=org.id,
        base_currency="USD",
        quote_currency="LRD",
        rate=Decimal("0.00555556"),  # 1 LRD = 0.00555556 USD (example assumption)
        effective_date=date(2027, 1, 1),
        source="manual",
    )
    report2 = service.generate(
        user.id,
        org.id,
        report_type="financial",
        title="FX2",
        period_start=date(2027, 1, 1),
        period_end=date(2027, 1, 31),
    )
    finance2 = (report2.content or {}).get("metrics", {}).get("finance", {})
    assert finance2["fx"]["converted"] is True
    assert finance2["income"] is not None
    assert finance2["income"] > 0
