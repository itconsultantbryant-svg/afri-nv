from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.finance.infrastructure.models import Vendor
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.procurement.infrastructure.dependencies import get_procurement_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.unit
def test_rfq_quote_compare_and_award_updates_vendor_master_link() -> None:
    user, org = _tenant("rfq@novixa.ai", "rfq-org")
    service = get_procurement_service()
    vendor_a = Vendor.objects.create(organization_id=org.id, name="Acme Supplies")
    vendor_b = Vendor.objects.create(organization_id=org.id, name="Beta Traders")

    pr = service.create_request(
        user.id,
        org.id,
        {
            "title": "Office chairs",
            "quantity": "10",
            "estimated_unit_cost": "100.00",
            "currency": "USD",
        },
    )
    service.decide_request(user.id, org.id, pr.id, "approve")

    rfq = service.create_rfq(
        user.id, org.id, {"purchase_request_id": str(pr.id), "title": "Chair RFQ"}
    )
    service.add_rfq_quote(
        user.id, org.id, rfq.id, {"vendor_id": str(vendor_a.id), "amount": "120.00", "lead_days": 5}
    )
    q2 = service.add_rfq_quote(
        user.id, org.id, rfq.id, {"vendor_id": str(vendor_b.id), "amount": "95.00", "lead_days": 7}
    )

    comparison = service.compare_rfq_quotes(user.id, org.id, rfq.id)
    assert comparison["status"] == "open"
    quotes = {q["vendor_name"]: q for q in comparison["quotes"]}
    assert quotes["Beta Traders"]["is_lowest_amount"] is True
    assert quotes["Acme Supplies"]["is_fastest"] is True

    awarded = service.select_rfq_quote(user.id, org.id, rfq.id, q2.id)
    assert awarded.status == "awarded"
    pr.refresh_from_db()
    assert pr.vendor_id == vendor_b.id
    assert pr.vendor_name == "Beta Traders"
    assert str(pr.estimated_unit_cost) == "95.00"

    listed = service.list_rfqs(user.id, org.id)
    assert len(listed) == 1
    assert listed[0].awarded_quote_id == q2.id
    assert len(list(listed[0].quotes.all())) == 2
