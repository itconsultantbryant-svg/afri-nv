from __future__ import annotations

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.application.dto import RegisterUserDTO
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.infrastructure.models import User
from apps.organizations.application.dto import CreateOrganizationDTO
from apps.organizations.infrastructure.dependencies import get_organization_service


def _tenant(email: str, slug: str):
    user, _ = get_auth_service().register(RegisterUserDTO(email=email, password="securepass123"))
    org = get_organization_service().create(
        user.id, CreateOrganizationDTO(name=f"{slug} Org", slug=slug)
    )
    client = APIClient()
    client.force_authenticate(user=User.objects.get(pk=user.id))
    return user, org, client


@pytest.mark.django_db
@pytest.mark.integration
def test_projects_tasks_progress_and_isolation() -> None:
    _, org, client = _tenant("projects@novixa.ai", "projects-org")
    project = client.post(
        "/api/v1/projects/projects/",
        {
            "organization_id": str(org.id),
            "name": "Website launch",
            "description": "Three month launch project",
            "status": "active",
            "priority": "high",
            "budget_amount": "5000.00",
            "due_date": "2027-03-31",
        },
        format="json",
    )
    assert project.status_code == status.HTTP_201_CREATED, project.data
    project_id = project.data["id"]

    task = client.post(
        "/api/v1/projects/tasks/",
        {
            "organization_id": str(org.id),
            "project_id": project_id,
            "title": "Design homepage",
            "status": "in_progress",
            "priority": "high",
            "due_date": "2026-01-01",
            "estimated_hours": "8.00",
        },
        format="json",
    )
    assert task.status_code == status.HTTP_201_CREATED, task.data
    task_id = task.data["id"]

    done = client.patch(
        f"/api/v1/projects/tasks/{task_id}/?organization_id={org.id}",
        {"status": "done", "logged_hours": "7.50"},
        format="json",
    )
    assert done.status_code == status.HTTP_200_OK
    assert done.data["completed_at"] is not None

    payload = client.get(f"/api/v1/projects/projects/?organization_id={org.id}")
    assert payload.status_code == status.HTTP_200_OK
    assert payload.data[0]["progress"] == 100
    assert payload.data[0]["task_count"] == 1

    _, _, other_client = _tenant("projects-other@novixa.ai", "projects-other")
    denied = other_client.get(f"/api/v1/projects/tasks/?organization_id={org.id}")
    assert denied.status_code == status.HTTP_403_FORBIDDEN
    bad = client.post(
        "/api/v1/projects/tasks/",
        {
            "organization_id": str(org.id),
            "project_id": "00000000-0000-0000-0000-000000000000",
            "title": "Orphan",
        },
        format="json",
    )
    assert bad.status_code == status.HTTP_404_NOT_FOUND
