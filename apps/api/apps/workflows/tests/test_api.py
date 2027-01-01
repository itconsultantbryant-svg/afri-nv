"""Workflow API tests."""

from __future__ import annotations

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.infrastructure.models import User
from apps.organizations.infrastructure.models import Membership, Organization


@pytest.mark.django_db
@pytest.mark.integration
def test_workflow_api_create_list() -> None:
    user = User.objects.create_user(email="wfapi@novixa.ai", password="securepass123")
    org = Organization.objects.create(name="API Org", slug="api-org")
    Membership.objects.create(user=user, organization=org, role="owner")

    client = APIClient()
    client.force_authenticate(user=user)

    create_resp = client.post(
        reverse("workflows:list-create"),
        {
            "organization_id": str(org.id),
            "name": "Lead Sync",
            "definition": {"trigger": "webhook"},
            "status": "draft",
        },
        format="json",
    )
    assert create_resp.status_code == status.HTTP_201_CREATED

    list_resp = client.get(
        reverse("workflows:list-create"),
        {"organization_id": str(org.id)},
    )
    assert list_resp.status_code == status.HTTP_200_OK
    assert len(list_resp.data) == 1


@pytest.mark.django_db
@pytest.mark.integration
def test_workflow_templates_catalog_and_apply_creates_valid_draft() -> None:
    user = User.objects.create_user(email="wftpl@novixa.ai", password="securepass123")
    org = Organization.objects.create(name="Template Org", slug="template-org")
    Membership.objects.create(user=user, organization=org, role="owner")

    client = APIClient()
    client.force_authenticate(user=user)

    catalog = client.get(reverse("workflows:templates"), {"organization_id": str(org.id)})
    assert catalog.status_code == status.HTTP_200_OK, catalog.data
    ids = {row["id"] for row in catalog.data}
    assert {
        "employee_onboarding",
        "invoice_approval",
        "expense_management",
        "customer_followups",
        "payment_reminders",
        "project_reporting",
        "meeting_preparation",
        "procurement",
        "leave_management",
        "monthly_financial_reporting",
    } <= ids

    # Every template applies cleanly and validates.
    from apps.workflows.domain.templates import TEMPLATES

    for template in TEMPLATES:
        applied = client.post(
            reverse("workflows:template-apply", kwargs={"template_id": template["id"]}),
            {"organization_id": str(org.id)},
            format="json",
        )
        assert applied.status_code == status.HTTP_201_CREATED, (template["id"], applied.data)
        assert applied.data["status"] == "draft"
        assert applied.data["organization_id"] == str(org.id)
        validation = client.post(
            reverse("workflows:validate", kwargs={"workflow_id": applied.data["id"]}),
            {},
            format="json",
        )
        assert validation.status_code == status.HTTP_200_OK
        assert validation.data["valid"] is True, (template["id"], validation.data)

    # Unknown template and non-member org are rejected.
    missing = client.post(
        reverse("workflows:template-apply", kwargs={"template_id": "does-not-exist"}),
        {"organization_id": str(org.id)},
        format="json",
    )
    assert missing.status_code == status.HTTP_404_NOT_FOUND

    # The expense template executes: >$200 notifies and creates a review task;
    # <=$200 stops at the filter.
    from apps.workflows.application.executor import execute_workflow_definition
    from apps.workflows.domain.templates import get_template

    expense_tpl = get_template("expense_management")
    assert expense_tpl is not None
    from apps.dashboard.infrastructure.models import Notification
    from apps.projects.infrastructure.models import ProjectTask

    big = execute_workflow_definition(
        expense_tpl["definition"],
        {"amount": 350, "description": "Flights"},
        organization_id=str(org.id),
        actor_id=str(user.id),
    )
    assert big["processed"] is True
    assert Notification.objects.filter(user=user, organization_id=org.id).exists()
    assert ProjectTask.objects.filter(organization_id=org.id, title__contains="Flights").exists()

    small = execute_workflow_definition(
        expense_tpl["definition"],
        {"amount": 50, "description": "Pens"},
        organization_id=str(org.id),
        actor_id=str(user.id),
    )
    assert small["processed"] is True
    assert not ProjectTask.objects.filter(
        organization_id=org.id, title="Review expense Pens"
    ).exists()

    outsider = User.objects.create_user(email="wftpl-out@novixa.ai", password="securepass123")
    outsider_client = APIClient()
    outsider_client.force_authenticate(user=outsider)
    denied = outsider_client.get(reverse("workflows:templates"), {"organization_id": str(org.id)})
    assert denied.status_code in {400, 403, 404}
