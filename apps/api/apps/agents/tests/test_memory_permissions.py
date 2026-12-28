from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.agents.infrastructure.dependencies import get_agent_service
from apps.agents.infrastructure.models import Agent, AgentMemory, AgentTask
from apps.core.domain.exceptions import PermissionDeniedError
from apps.finance.infrastructure.models import ApprovalRequest, Expense
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.infrastructure.models import Organization


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    user = User.objects.get(pk=user.id)
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    return user, Organization.objects.get(pk=org.id)


@pytest.mark.django_db
@pytest.mark.integration
def test_agent_memory_api_crud_and_isolation() -> None:
    user, org = _tenant("memory@novixa.ai", "memory-org")
    other_user, other_org = _tenant("memory-other@novixa.ai", "memory-other")
    service = get_agent_service()
    service.list_agents(user.id, org.id)
    agent = Agent.objects.filter(organization_id=org.id).first()
    assert agent is not None
    service.list_agents(other_user.id, other_org.id)

    client = APIClient()
    client.force_authenticate(user=user)
    created = client.post(
        "/api/v1/agents/memories/",
        {
            "organization_id": str(org.id),
            "agent_id": str(agent.id),
            "key": "invoice_terms",
            "value": {"text": "Invoices are due in 14 days"},
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED, created.data
    memory_id = created.data["id"]

    listed = client.get(f"/api/v1/agents/memories/?organization_id={org.id}")
    assert listed.status_code == status.HTTP_200_OK
    assert [row["key"] for row in listed.data] == ["invoice_terms"]
    assert listed.data[0]["agent_name"] == agent.name

    # Other organization cannot read this tenant's memories or write to its agent.
    other_client = APIClient()
    other_client.force_authenticate(user=other_user)
    other_list = other_client.get(f"/api/v1/agents/memories/?organization_id={other_org.id}")
    assert other_list.status_code == status.HTTP_200_OK
    assert other_list.data == []
    cross = other_client.post(
        "/api/v1/agents/memories/",
        {
            "organization_id": str(other_org.id),
            "agent_id": str(agent.id),
            "key": "hijack",
            "value": {"text": "nope"},
        },
        format="json",
    )
    assert cross.status_code in {status.HTTP_400_BAD_REQUEST, status.HTTP_404_NOT_FOUND}
    assert not AgentMemory.objects.filter(key="hijack").exists()

    deleted = client.delete(f"/api/v1/agents/memories/{memory_id}/?organization_id={org.id}")
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    assert not AgentMemory.objects.filter(pk=memory_id).exists()


@pytest.mark.django_db
@pytest.mark.integration
def test_agent_memory_command_and_prompt_injection(monkeypatch) -> None:
    user, org = _tenant("memory-cmd@novixa.ai", "memory-cmd")
    service = get_agent_service()
    service.list_agents(user.id, org.id)
    agent = Agent.objects.filter(organization_id=org.id).first()
    assert agent is not None

    saved = service.command(
        user.id,
        org.id,
        "Remember invoice_terms: invoices are due in 14 days",
        agent_id=agent.id,
        mode="create",
    )
    assert saved["metadata"]["tool"] == "memory_saved"
    assert saved["status"] == "completed"
    memory = AgentMemory.objects.get(agent=agent, key="invoice_terms")
    assert memory.value["text"] == "invoices are due in 14 days"

    recalled = service.command(
        user.id,
        org.id,
        "What do you remember?",
        agent_id=agent.id,
        mode="ask",
    )
    assert recalled["metadata"]["tool"] == "memory_recall"
    assert "invoice_terms" in recalled["answer"]

    # Read-only mode does not write memory.
    rejected = service.command(
        user.id, org.id, "Remember that the office is closed", agent_id=agent.id, mode="ask"
    )
    assert rejected["metadata"]["tool_status"] == "read_only"
    assert not AgentMemory.objects.filter(key="the_office_is_closed").exists()

    captured: dict = {}

    def fake_specialize(agent_arg, prompt, context):
        captured["context"] = context
        captured["prompt"] = prompt
        return "ok", 0, []

    monkeypatch.setattr(service, "_specialize_response", fake_specialize)
    # A prompt that falls through tool routing uses the specialization context.
    service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {
                "title": "Write a strategic memo",
                "description": "Write a strategic memo for next quarter",
                "agent_id": str(agent.id),
                "metadata": {"mode": "ask"},
                "execute": True,
            },
        ).id,
    )
    assert captured.get("context", {}).get("task_id")


@pytest.mark.django_db
@pytest.mark.integration
def test_agent_permissions_gate_prepare_and_execute(monkeypatch) -> None:
    user, org = _tenant("agent-perm@novixa.ai", "agent-perm")
    service = get_agent_service()

    read_only_agent = Agent.objects.create(
        organization=org,
        type=Agent.Type.FINANCE,
        name="Read-only finance",
        department="Finance",
        permissions=["read"],
        tools=["finance"],
    )
    task = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {
                "title": "Record a 500 rent expense",
                "agent_id": str(read_only_agent.id),
            },
        ).id,
    )
    assert task.status == AgentTask.Status.COMPLETED
    assert task.metadata["tool"] == "permission_denied"
    assert task.metadata["tool_status"] == "needs_permission"
    assert Expense.objects.filter(organization_id=org.id).count() == 0

    # With prepare permission, expense is drafted and gated by approval.
    prep_agent = Agent.objects.create(
        organization=org,
        type=Agent.Type.FINANCE,
        name="Preparer finance",
        department="Finance",
        permissions=["read", "prepare"],
        tools=["finance"],
    )
    prepared_task = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {
                "title": "Record a 250 rent expense",
                "agent_id": str(prep_agent.id),
            },
        ).id,
    )
    assert prepared_task.status == AgentTask.Status.AWAITING_APPROVAL
    assert Expense.objects.filter(organization_id=org.id).count() == 1
    approval_id = prepared_task.metadata.get("finance_approval_id")
    assert approval_id
    assert ApprovalRequest.objects.filter(pk=approval_id).exists()

    # Execute mode requires the explicit execute permission.
    execute_task = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {
                "title": "Record a 75 internet expense",
                "agent_id": str(prep_agent.id),
                "metadata": {"mode": "execute"},
            },
        ).id,
    )
    assert execute_task.metadata["tool"] == "permission_denied"
    assert execute_task.metadata["tool_status"] == "needs_permission"
    assert Expense.objects.filter(organization_id=org.id).count() == 1

    # Execute permission allows execute mode; if task requires approval it still queues.
    exec_agent = Agent.objects.create(
        organization=org,
        type=Agent.Type.FINANCE,
        name="Executor finance",
        department="Finance",
        permissions=["read", "prepare", "execute"],
        tools=["finance"],
    )
    exec_result = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {
                "title": "Record a 80 internet expense",
                "agent_id": str(exec_agent.id),
                "metadata": {"mode": "execute"},
            },
        ).id,
    )
    assert exec_result.metadata.get("tool") != "permission_denied"
    assert Expense.objects.filter(organization_id=org.id).count() == 2


@pytest.mark.django_db
@pytest.mark.integration
def test_agent_approval_executes_linked_finance_approval() -> None:
    user, org = _tenant("agent-approve@novixa.ai", "agent-approve")
    service = get_agent_service()
    agent = Agent.objects.create(
        organization=org,
        type=Agent.Type.FINANCE,
        name="Finance preparer",
        department="Finance",
        permissions=["read", "prepare"],
        tools=["finance"],
    )
    task = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {"title": "Record a 300 rent expense", "agent_id": str(agent.id)},
        ).id,
    )
    assert task.status == AgentTask.Status.AWAITING_APPROVAL
    approval = ApprovalRequest.objects.get(pk=task.metadata["finance_approval_id"])
    assert approval.status == ApprovalRequest.Status.PENDING

    approved = service.approve_task(user.id, org.id, task.id, True, notes="Approved")
    assert approved.status == AgentTask.Status.COMPLETED
    assert approved.approval_status == "approved"
    approval.refresh_from_db()
    assert approval.status == ApprovalRequest.Status.APPROVED
    expense = Expense.objects.get(pk=approval.entity_id)
    assert expense.status == Expense.Status.APPROVED

    # Non-approver roles cannot approve tasks.
    member = User.objects.create_user(email="agent-member@novixa.ai", password="securepass123")
    from apps.organizations.infrastructure.models import Membership

    Membership.objects.create(organization=org, user=member, role="member")
    second = service.execute_task(
        user.id,
        org.id,
        service.create_task(
            user.id,
            org.id,
            {"title": "Record a 50 rent expense", "agent_id": str(agent.id)},
        ).id,
    )
    with pytest.raises(PermissionDeniedError):
        service.approve_task(member.id, org.id, second.id, True)
