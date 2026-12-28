"""Projects & tasks application service."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.projects.infrastructure.models import Project, ProjectTask

_WRITER_ROLES = frozenset({"owner", "admin", "member"})
_PROJECT_FIELDS = {
    "name",
    "description",
    "status",
    "priority",
    "start_date",
    "due_date",
    "budget_amount",
    "actual_spend",
    "currency",
    "team",
}
_TASK_FIELDS = {
    "title",
    "description",
    "status",
    "priority",
    "assignee_name",
    "assignee_id",
    "due_date",
    "estimated_hours",
    "logged_hours",
}


class ProjectsService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def _role(self, user_id: UUID, organization_id: UUID) -> str:
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            from apps.organizations.domain.exceptions import NotOrganizationMemberError

            raise NotOrganizationMemberError()
        return membership.role

    def _require_member(self, user_id: UUID, organization_id: UUID) -> str:
        return self._role(user_id, organization_id)

    def _require_writer(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in _WRITER_ROLES:
            raise PermissionDeniedError("Your role cannot modify projects.")
        return role

    def _project(self, organization_id: UUID, project_id: UUID) -> Project:
        project = Project.objects.filter(pk=project_id, organization_id=organization_id).first()
        if project is None:
            raise NotFoundError("Project not found.")
        return project

    def list_projects(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[Project]:
        self._require_member(actor_id, organization_id)
        qs = Project.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("priority"):
            qs = qs.filter(priority=filters["priority"])
        return list(qs[:300])

    def get_project(self, actor_id: UUID, organization_id: UUID, project_id: UUID) -> Project:
        self._require_member(actor_id, organization_id)
        return self._project(organization_id, project_id)

    def create_project(self, actor_id: UUID, organization_id: UUID, data: dict) -> Project:
        self._require_writer(actor_id, organization_id)
        if not str(data.get("name", "")).strip():
            raise ValidationError("Project name is required.")
        payload = {k: data[k] for k in _PROJECT_FIELDS if k in data and data[k] is not None}
        return Project.objects.create(
            organization_id=organization_id,
            owner_id=actor_id,
            created_by_id=actor_id,
            **payload,
        )

    def update_project(
        self, actor_id: UUID, organization_id: UUID, project_id: UUID, data: dict
    ) -> Project:
        self._require_writer(actor_id, organization_id)
        project = self._project(organization_id, project_id)
        for key in _PROJECT_FIELDS:
            if key in data:
                setattr(project, key, data[key])
        project.save()
        return project

    def delete_project(self, actor_id: UUID, organization_id: UUID, project_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        project = self._project(organization_id, project_id)
        project.delete()

    def list_tasks(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[ProjectTask]:
        self._require_member(actor_id, organization_id)
        qs = ProjectTask.objects.filter(organization_id=organization_id).select_related("project")
        filters = filters or {}
        if filters.get("project_id"):
            qs = qs.filter(project_id=filters["project_id"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("assignee_id"):
            qs = qs.filter(assignee_id=filters["assignee_id"])
        return list(qs[:500])

    def create_task(self, actor_id: UUID, organization_id: UUID, data: dict) -> ProjectTask:
        self._require_writer(actor_id, organization_id)
        project = self._project(organization_id, data.get("project_id"))
        if not str(data.get("title", "")).strip():
            raise ValidationError("Task title is required.")
        payload = {k: data[k] for k in _TASK_FIELDS if k in data and k != "project_id"}
        task = ProjectTask.objects.create(
            organization_id=organization_id,
            project=project,
            created_by_id=actor_id,
            **payload,
        )
        if task.status == ProjectTask.Status.DONE:
            task.completed_at = timezone.now()
            task.save(update_fields=["completed_at", "updated_at"])
        return task

    def update_task(
        self, actor_id: UUID, organization_id: UUID, task_id: UUID, data: dict
    ) -> ProjectTask:
        self._require_writer(actor_id, organization_id)
        task = (
            ProjectTask.objects.filter(pk=task_id, organization_id=organization_id)
            .select_related("project")
            .first()
        )
        if task is None:
            raise NotFoundError("Task not found.")
        previous_status = task.status
        for key in _TASK_FIELDS:
            if key in data:
                setattr(task, key, data[key])
        if "logged_hours" in data:
            try:
                if Decimal(str(task.logged_hours)) < 0:
                    raise ValidationError("Logged hours cannot be negative.")
            except Exception as exc:
                raise ValidationError("Logged hours must be a valid number.") from exc
        if task.status == ProjectTask.Status.DONE and previous_status != ProjectTask.Status.DONE:
            task.completed_at = timezone.now()
        if task.status != ProjectTask.Status.DONE:
            task.completed_at = None
        task.save()
        return task

    def delete_task(self, actor_id: UUID, organization_id: UUID, task_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        deleted, _ = ProjectTask.objects.filter(
            pk=task_id, organization_id=organization_id
        ).delete()
        if not deleted:
            raise NotFoundError("Task not found.")

    def project_payload(self, project: Project) -> dict:
        tasks = list(project.tasks.all())
        total = len(tasks)
        done = sum(1 for task in tasks if task.status == ProjectTask.Status.DONE)
        overdue = sum(
            1
            for task in tasks
            if task.status != ProjectTask.Status.DONE
            and task.due_date is not None
            and task.due_date < timezone.localdate()
        )
        return {
            "progress": round((done / total) * 100) if total else 0,
            "task_count": total,
            "completed_tasks": done,
            "overdue_tasks": overdue,
            "open_tasks": total - done,
        }

    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        projects = Project.objects.filter(organization_id=organization_id)
        tasks = ProjectTask.objects.filter(organization_id=organization_id)
        today = timezone.localdate()
        return {
            "projects": projects.count(),
            "active_projects": projects.filter(status=Project.Status.ACTIVE).count(),
            "tasks": tasks.count(),
            "open_tasks": tasks.exclude(status=ProjectTask.Status.DONE).count(),
            "completed_tasks": tasks.filter(status=ProjectTask.Status.DONE).count(),
            "overdue_tasks": tasks.exclude(status=ProjectTask.Status.DONE)
            .filter(due_date__lt=today)
            .count(),
        }
