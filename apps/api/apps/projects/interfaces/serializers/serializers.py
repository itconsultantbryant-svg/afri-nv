from __future__ import annotations

from rest_framework import serializers

from apps.projects.infrastructure.models import Project, ProjectTask


class ProjectSerializer(serializers.ModelSerializer):
    progress = serializers.SerializerMethodField()
    task_count = serializers.SerializerMethodField()
    completed_tasks = serializers.SerializerMethodField()
    overdue_tasks = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = "__all__"

    def _stats(self, obj: Project) -> dict:
        tasks = list(obj.tasks.all())
        done = sum(1 for task in tasks if task.status == ProjectTask.Status.DONE)
        from django.utils import timezone

        today = timezone.localdate()
        overdue = sum(
            1
            for task in tasks
            if task.status != ProjectTask.Status.DONE
            and task.due_date is not None
            and task.due_date < today
        )
        return {
            "progress": round((done / len(tasks)) * 100) if tasks else 0,
            "task_count": len(tasks),
            "completed_tasks": done,
            "overdue_tasks": overdue,
        }

    def get_progress(self, obj: Project) -> int:
        return self._stats(obj)["progress"]

    def get_task_count(self, obj: Project) -> int:
        return self._stats(obj)["task_count"]

    def get_completed_tasks(self, obj: Project) -> int:
        return self._stats(obj)["completed_tasks"]

    def get_overdue_tasks(self, obj: Project) -> int:
        return self._stats(obj)["overdue_tasks"]


class ProjectWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.CharField(required=False, default="planning")
    priority = serializers.CharField(required=False, default="medium")
    start_date = serializers.DateField(required=False, allow_null=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    budget_amount = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default="0.00"
    )
    actual_spend = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default="0.00"
    )
    currency = serializers.CharField(required=False, default="USD", max_length=8)
    team = serializers.ListField(required=False, default=list)


class ProjectUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    status = serializers.CharField(required=False)
    priority = serializers.CharField(required=False)
    start_date = serializers.DateField(required=False, allow_null=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    budget_amount = serializers.DecimalField(required=False, max_digits=18, decimal_places=2)
    actual_spend = serializers.DecimalField(required=False, max_digits=18, decimal_places=2)
    currency = serializers.CharField(required=False, max_length=8)
    team = serializers.ListField(required=False)


class ProjectTaskSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)

    class Meta:
        model = ProjectTask
        fields = "__all__"


class ProjectTaskWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    project_id = serializers.UUIDField()
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.CharField(required=False, default="todo")
    priority = serializers.CharField(required=False, default="medium")
    assignee_name = serializers.CharField(required=False, allow_blank=True, default="")
    assignee_id = serializers.UUIDField(required=False, allow_null=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.DecimalField(
        max_digits=8, decimal_places=2, required=False, default="0.00"
    )
    logged_hours = serializers.DecimalField(
        max_digits=8, decimal_places=2, required=False, default="0.00"
    )


class ProjectTaskUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    status = serializers.CharField(required=False)
    priority = serializers.CharField(required=False)
    assignee_name = serializers.CharField(required=False, allow_blank=True)
    assignee_id = serializers.UUIDField(required=False, allow_null=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.DecimalField(required=False, max_digits=8, decimal_places=2)
    logged_hours = serializers.DecimalField(required=False, max_digits=8, decimal_places=2)
