from __future__ import annotations

import pytest

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.automations.application.dto import TriggerAutomationDTO
from apps.automations.infrastructure.dependencies import get_automation_service
from apps.automations.infrastructure.models import AutomationRun
from apps.crm.infrastructure.models import Contact
from apps.dashboard.infrastructure.models import Notification
from apps.finance.application.services import FinanceService
from apps.finance.domain.exceptions import MakerCheckerError
from apps.finance.infrastructure.models import ApprovalRequest
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Membership, Organization
from apps.projects.infrastructure.models import Project, ProjectTask
from apps.workflows.application.executor import execute_workflow_definition
from apps.workflows.infrastructure.models import Workflow


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    user = User.objects.get(pk=user.id)
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, Organization.objects.get(pk=org.id)


@pytest.mark.django_db
@pytest.mark.integration
def test_workflow_branches_and_real_actions() -> None:
    user, org = _tenant("wf-exec@novixa.ai", "wf-exec")
    definition = {
        "nodes": [
            {"id": "trigger", "type": "workflow", "data": {"kind": "trigger", "subtype": "manual"}},
            {
                "id": "check",
                "type": "workflow",
                "data": {
                    "kind": "condition",
                    "subtype": "if",
                    "config": {"expression": "{{input.amount}} > 100"},
                },
            },
            {
                "id": "high",
                "type": "workflow",
                "data": {
                    "kind": "action",
                    "subtype": "notify",
                    "config": {"title": "High value", "message": "Amount over 100"},
                },
            },
            {
                "id": "low",
                "type": "workflow",
                "data": {
                    "kind": "action",
                    "subtype": "notify",
                    "config": {"title": "Low value", "message": "Amount under limit"},
                },
            },
            {
                "id": "task",
                "type": "workflow",
                "data": {
                    "kind": "action",
                    "subtype": "create_task",
                    "config": {"title": "Follow up on order", "priority": "high"},
                },
            },
            {
                "id": "crm",
                "type": "workflow",
                "data": {
                    "kind": "action",
                    "subtype": "crm",
                    "config": {
                        "action": "create_contact",
                        "first_name": "Grace",
                        "last_name": "Hopper",
                        "email": "grace@example.com",
                    },
                },
            },
        ],
        "edges": [
            {"id": "e1", "source": "trigger", "target": "check"},
            {"id": "e2", "source": "check", "target": "high", "sourceHandle": "true"},
            {"id": "e3", "source": "check", "target": "low", "sourceHandle": "false"},
            {"id": "e4", "source": "high", "target": "task"},
            {"id": "e5", "source": "task", "target": "crm"},
        ],
    }
    result = execute_workflow_definition(
        definition,
        {"amount": 250},
        organization_id=str(org.id),
        actor_id=str(user.id),
    )
    assert result["processed"] is True
    executed = [step["id"] for step in result["steps"]]
    assert "high" in executed
    assert "low" not in executed
    assert "task" in executed
    assert "crm" in executed

    titles = list(
        Notification.objects.filter(organization_id=org.id).values_list("title", flat=True)
    )
    assert titles == ["High value"]
    project = Project.objects.filter(organization_id=org.id).get()
    assert project.name == "General"
    task = ProjectTask.objects.filter(organization_id=org.id).get()
    assert task.title == "Follow up on order"
    assert task.priority == "high"
    contact = Contact.objects.filter(organization_id=org.id).get()
    assert contact.email == "grace@example.com"
    assert contact.first_name == "Grace"

    # False branch with the same graph picks the low path and skips high/task/crm.
    Notification.objects.all().delete()
    result_low = execute_workflow_definition(
        definition, {"amount": 50}, organization_id=str(org.id), actor_id=str(user.id)
    )
    assert result_low["processed"] is True
    assert "high" not in [step["id"] for step in result_low["steps"]]
    assert "low" in [step["id"] for step in result_low["steps"]]
    assert list(Notification.objects.values_list("title", flat=True)) == ["Low value"]


@pytest.mark.django_db
@pytest.mark.integration
def test_filter_node_config_branch() -> None:
    user, org = _tenant("wf-filter@novixa.ai", "wf-filter")
    definition = {
        "nodes": [
            {"id": "trigger", "type": "workflow", "data": {"kind": "trigger", "subtype": "manual"}},
            {
                "id": "filter",
                "type": "workflow",
                "data": {
                    "kind": "condition",
                    "subtype": "filter",
                    "config": {"field": "input.country", "operator": "equals", "value": "NG"},
                },
            },
            {
                "id": "yes",
                "type": "workflow",
                "data": {"kind": "action", "subtype": "notify", "config": {"title": "NG lead"}},
            },
        ],
        "edges": [
            {"id": "e1", "source": "trigger", "target": "filter"},
            {"id": "e2", "source": "filter", "target": "yes", "sourceHandle": "true"},
        ],
    }
    result = execute_workflow_definition(
        definition, {"country": "NG"}, organization_id=str(org.id), actor_id=str(user.id)
    )
    assert result["processed"] is True
    assert "yes" in [step["id"] for step in result["steps"]]


@pytest.mark.django_db
@pytest.mark.integration
def test_send_email_requires_human_approval_and_then_sends(monkeypatch) -> None:
    user, org = _tenant("wf-email@novixa.ai", "wf-email")
    approver = User.objects.create_user(email="wf-approver@novixa.ai", password="securepass123")
    Membership.objects.create(organization=org, user=approver, role="admin")
    sent: list[dict] = []

    def fake_send_mail(subject, message, from_email, recipient_list, fail_silently=False, **kwargs):
        sent.append(
            {
                "subject": subject,
                "message": message,
                "recipients": recipient_list,
                "from": from_email,
            }
        )
        return 1

    monkeypatch.setattr("django.core.mail.send_mail", fake_send_mail)

    definition = {
        "nodes": [
            {"id": "trigger", "type": "workflow", "data": {"kind": "trigger", "subtype": "manual"}},
            {
                "id": "email",
                "type": "workflow",
                "data": {
                    "kind": "action",
                    "subtype": "send_email",
                    "config": {
                        "to": "client@example.com",
                        "subject": "Welcome {{input.name}}",
                        "body": "Hello {{input.name}}",
                    },
                },
            },
        ],
        "edges": [{"id": "e1", "source": "trigger", "target": "email"}],
    }
    result = execute_workflow_definition(
        definition,
        {"name": "Ada"},
        organization_id=str(org.id),
        actor_id=str(user.id),
        run_id=None,
    )
    assert result["processed"] is True
    assert sent == []
    assert len(result["pending_approvals"]) == 1
    approval = ApprovalRequest.objects.get(pk=result["pending_approvals"][0])
    assert approval.entity_type == "workflow_email"
    assert approval.status == ApprovalRequest.Status.PENDING
    assert approval.metadata["to"] == "client@example.com"
    assert approval.metadata["subject"] == "Welcome Ada"
    assert approval.metadata["body"] == "Hello Ada"

    # The creator (maker) cannot approve their own request (maker-checker).
    service = FinanceService(membership_repository=_membership_repo())
    with pytest.raises(MakerCheckerError):
        service.decide_approval(user.id, org.id, approval.id, True)

    decided = service.decide_approval(approver.id, org.id, approval.id, True, "Looks good")
    assert decided.status == ApprovalRequest.Status.APPROVED
    assert len(sent) == 1
    assert sent[0]["recipients"] == ["client@example.com"]
    assert sent[0]["subject"] == "Welcome Ada"
    assert sent[0]["message"] == "Hello Ada"


def _membership_repo():
    from apps.organizations.infrastructure.repositories import DjangoMembershipRepository

    return DjangoMembershipRepository()


@pytest.mark.django_db
@pytest.mark.integration
def test_failed_http_node_marks_automation_run_failed() -> None:
    user, org = _tenant("wf-fail@novixa.ai", "wf-fail")
    workflow = Workflow.objects.create(
        organization=org,
        name="Blocked HTTP",
        status=Workflow.Status.ACTIVE,
        created_by=user,
        definition={
            "nodes": [
                {
                    "id": "trigger",
                    "type": "workflow",
                    "data": {"kind": "trigger", "subtype": "manual"},
                },
                {
                    "id": "http",
                    "type": "workflow",
                    "data": {
                        "kind": "action",
                        "subtype": "http_request",
                        "config": {
                            "url": "http://127.0.0.1:9/secret",
                            "method": "GET",
                            "retries": 0,
                        },
                    },
                },
            ],
            "edges": [{"id": "e1", "source": "trigger", "target": "http"}],
        },
    )
    run = get_automation_service().trigger(
        user.id,
        TriggerAutomationDTO(workflow_id=workflow.id, input_payload={"x": 1}),
    )
    stored = AutomationRun.objects.get(pk=run.id)
    assert stored.status == AutomationRun.Status.FAILED
    assert "not allowed" in stored.error_message
    assert stored.output_payload["processed"] is False
