from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.agents.infrastructure.dependencies import get_agent_service
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.workflows.infrastructure.models import Workflow


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, org


@pytest.mark.django_db
@pytest.mark.integration
def test_command_modes_read_only_and_activity_timeline() -> None:
    user, org = _tenant("modes@novixa.ai", "modes-org")
    service = get_agent_service()

    # Ask mode must not write finance records.
    result = service.command(
        user.id,
        org.id,
        "Record a 500 rent expense",
        mode="ask",
    )
    assert result["mode"] == "ask"
    assert result["metadata"]["tool_status"] == "read_only"
    assert result["requires_approval"] is False
    from apps.finance.infrastructure.models import Expense

    assert Expense.objects.filter(organization_id=org.id).count() == 0

    # Create mode drafts an approval-gated expense.
    create = service.command(
        user.id,
        org.id,
        "Record a 500 rent expense",
        mode="create",
    )
    assert create["requires_approval"] is True
    assert create["status"] == "awaiting_approval"
    assert Expense.objects.filter(organization_id=org.id).count() == 1

    # Approve mode request through the API and confirm Activity updates.
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))
    response = client.post(
        f"/api/v1/agents/tasks/{create['task_id']}/approve/?organization_id={org.id}",
        {},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK, response.data

    activity = client.get(f"/api/v1/agents/activity/?organization_id={org.id}")
    assert activity.status_code == status.HTTP_200_OK
    assert len(activity.data) == 2
    statuses = {row["mode"]: row["status"] for row in activity.data}
    assert statuses["ask"] == "needs_information"
    assert statuses["create"] == "completed"

    # Automate mode creates a real draft workflow, never an active one.
    automate = service.command(
        user.id,
        org.id,
        "When an expense is above 200, send it to the department head for approval",
        mode="automate",
    )
    assert automate["metadata"]["tool"] == "create_workflow_draft"
    wf = Workflow.objects.get(organization_id=org.id)
    assert wf.status == Workflow.Status.DRAFT
    assert len(wf.definition["nodes"]) == 2
