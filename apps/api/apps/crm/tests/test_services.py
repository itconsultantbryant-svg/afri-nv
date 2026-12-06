"""CRM service tests."""

from __future__ import annotations

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.crm.infrastructure.dependencies import get_crm_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


@pytest.mark.django_db
@pytest.mark.unit
def test_crm_lead_convert_and_pipeline() -> None:
    auth = get_auth_service()
    user, _tokens = auth.register(
        RegisterUserDTO(email="crm@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="CRM Org", slug="crm-org")
    )
    service = get_crm_service()
    company = service.create_company(user.id, org.id, {"name": "Acme Corp", "domain": "acme.test"})
    lead = service.create_lead(
        user.id,
        org.id,
        {"title": "Acme inbound", "company_id": company.id, "source": "web"},
    )
    opportunity = service.convert_lead(user.id, lead.id)
    assert opportunity.company_id == company.id
    assert "Opportunity" in opportunity.name

    pipeline = service.pipeline(user.id, org.id)
    assert any(pipeline.stages.values())


@pytest.mark.django_db
@pytest.mark.integration
def test_crm_call_feedback_insights_and_recommendations() -> None:
    auth = get_auth_service()
    user, _tokens = auth.register(
        RegisterUserDTO(email="client-insights@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="Insights Org", slug="insights-org")
    )
    service = get_crm_service()
    company = service.create_company(user.id, org.id, {"name": "BrightSoft Ltd"})
    contact = service.create_contact(
        user.id,
        org.id,
        {
            "company_id": company.id,
            "first_name": "Maya",
            "last_name": "Johnson",
            "email": "maya@brightsoft.test",
            "title": "Operations Manager",
        },
    )
    opportunity = service.create_opportunity(
        user.id,
        org.id,
        {
            "company_id": company.id,
            "contact_id": contact.id,
            "name": "BrightSoft proposal",
            "amount": "6400",
            "stage": "proposal",
        },
    )

    call = service.create_call(
        user.id,
        org.id,
        {
            "subject": "Discovery call",
            "contact_id": contact.id,
            "company_id": company.id,
            "opportunity_id": opportunity.id,
            "direction": "outbound",
            "outcome": "interested",
            "notes": "Asked for training plan",
            "duration_minutes": 24,
            "completed_at": timezone.now(),
        },
    )
    assert call.type == "call"
    assert call.contact_id == contact.id
    assert call.company_id == company.id
    assert call.outcome == "interested"

    feedback = service.create_feedback(
        user.id,
        org.id,
        {
            "contact_id": contact.id,
            "company_id": company.id,
            "opportunity_id": opportunity.id,
            "activity_id": call.id,
            "source": "call",
            "rating": 2,
            "comment": "Training invite arrived late",
            "tags": ["onboarding"],
        },
    )
    assert feedback.sentiment == "negative"
    assert feedback.follow_up_required is True

    insights = service.client_insights(user.id, contact.id)
    assert insights["contact"].id == contact.id
    assert insights["company"].id == company.id
    assert insights["call_count"] == 1
    assert insights["average_rating"] == 2.0
    assert insights["open_opportunity_count"] == 1
    assert insights["recommendations"]
    assert insights["recommendations"][0]["type"] == "feedback_recovery"

    recommendations = service.recommendations(user.id, org.id)
    assert any(item["type"] == "feedback_recovery" for item in recommendations)

    client = APIClient()
    # Product APIs are gated by subscription/onboarding auth; other API tests
    # in this repo use force_authenticate to exercise views directly.
    client.force_authenticate(user=User.objects.get(pk=user.id))
    insights_resp = client.get(
        reverse("crm:client-insights", kwargs={"contact_id": contact.id})
    )
    assert insights_resp.status_code == status.HTTP_200_OK
    assert insights_resp.data["contact"]["id"] == str(contact.id)
    assert insights_resp.data["average_rating"] == 2.0

    feedback_resp = client.get(
        reverse("crm:feedback") + f"?organization_id={org.id}&contact_id={contact.id}"
    )
    assert feedback_resp.status_code == status.HTTP_200_OK
    assert feedback_resp.data[0]["id"] == str(feedback.id)
