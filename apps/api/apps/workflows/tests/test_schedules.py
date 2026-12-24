"""Workflow schedule trigger tests."""

from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.automations.infrastructure.models import AutomationRun
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.workflows.application.dto import CreateWorkflowDTO
from apps.workflows.application.scheduler import (
    is_due,
    run_due_workflows,
    schedule_intervals,
)
from apps.workflows.infrastructure.dependencies import get_workflow_service


def test_schedule_interval_parsing() -> None:
    hourly = {
        "nodes": [
            {
                "id": "t1",
                "data": {
                    "kind": "trigger",
                    "subtype": "schedule",
                    "config": {"interval": "1h"},
                },
            }
        ]
    }
    assert schedule_intervals(hourly) == [3600]
    cron = {
        "nodes": [{"id": "t1", "data": {"subtype": "schedule", "config": {"cron": "*/15 * * * *"}}}]
    }
    assert schedule_intervals(cron) == [900]
    assert schedule_intervals({"nodes": [{"id": "t1", "data": {"subtype": "schedule"}}]}) == [3600]


@pytest.mark.django_db
@pytest.mark.unit
def test_due_workflow_triggers_once() -> None:
    user, _ = get_auth_service().register(
        RegisterUserDTO(email="wfsched@novixa.ai", password="securepass123")
    )
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name="WF Sched", slug="wf-sched")
    )
    definition = {
        "nodes": [
            {
                "id": "trigger-1",
                "data": {
                    "kind": "trigger",
                    "subtype": "schedule",
                    "label": "Hourly",
                    "config": {"interval": "1h"},
                },
            }
        ],
        "edges": [],
    }
    workflow = get_workflow_service().create(
        user.id,
        CreateWorkflowDTO(
            organization_id=org.id,
            name="Hourly sync",
            description="",
            definition=definition,
            status="active",
        ),
    )

    first = run_due_workflows()
    assert first["triggered"] == 1
    run = AutomationRun.objects.get(workflow_id=workflow.id)
    assert run.input_payload["source"] == "schedule"
    assert run.status == AutomationRun.Status.SUCCEEDED

    second = run_due_workflows()
    assert second["triggered"] == 0
    assert second["skipped"] >= 1
    assert AutomationRun.objects.filter(workflow_id=workflow.id).count() == 1


def test_is_due_slack() -> None:
    from datetime import timedelta

    from django.utils import timezone

    now = timezone.now()
    assert is_due(None, 3600, now) is True
    assert is_due(now - timedelta(minutes=56), 3600, now) is True
    assert is_due(now - timedelta(minutes=30), 3600, now) is False
