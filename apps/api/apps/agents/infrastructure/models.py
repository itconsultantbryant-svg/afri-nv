"""Agents ORM models."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel


class Agent(BaseModel):
    class Type(models.TextChoices):
        SALES = "sales", "Sales"
        MARKETING = "marketing", "Marketing"
        HR = "hr", "HR"
        FINANCE = "finance", "Finance"
        LEGAL = "legal", "Legal"
        RESEARCH = "research", "Research"
        SUPPORT = "support", "Support"
        EXECUTIVE = "executive", "Executive"
        OPERATIONS = "operations", "Operations"
        PROJECTS = "projects", "Projects"
        PROCUREMENT = "procurement", "Procurement"
        ADMINISTRATION = "administration", "Administration"
        FINANCE_ANALYST = "finance_analyst", "Finance analyst"
        AUDIT = "audit", "Internal audit"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ARCHIVED = "archived", "Archived"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="agents"
    )
    type = models.CharField(max_length=32, choices=Type.choices, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    system_prompt = models.TextField(blank=True, default="")
    tools = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    config = models.JSONField(default=dict, blank=True)
    # AI employee profile
    department = models.CharField(max_length=128, blank=True, default="", db_index=True)
    job_title = models.CharField(max_length=255, blank=True, default="")
    responsibilities = models.JSONField(default=list, blank=True)
    objectives = models.JSONField(default=list, blank=True)
    kpis = models.JSONField(default=list, blank=True)
    permissions = models.JSONField(default=list, blank=True)
    approval_authority = models.CharField(max_length=255, blank=True, default="")
    work_schedule = models.CharField(max_length=128, blank=True, default="")
    reporting_frequency = models.CharField(max_length=64, blank=True, default="")
    supervisor = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reports",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    onboarding_completed = models.BooleanField(default=True)
    performance_target = models.JSONField(default=dict, blank=True)
    avatar_color = models.CharField(max_length=32, blank=True, default="")
    hired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "agents_agent"
        ordering = ("department", "name")
        indexes = [
            models.Index(fields=["organization", "type"]),
            models.Index(fields=["organization", "department", "status"]),
        ]

    def __str__(self) -> str:
        return self.name


class AgentTask(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In progress"
        WAITING_INFORMATION = "waiting_information", "Waiting for information"
        AWAITING_APPROVAL = "awaiting_approval", "Awaiting approval"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="agent_tasks"
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks"
    )
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="subtasks"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    department = models.CharField(max_length=128, blank=True, default="")
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.ASSIGNED, db_index=True
    )
    progress = models.PositiveSmallIntegerField(default=0)
    deadline = models.DateTimeField(null=True, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_agent_tasks",
    )
    result = models.TextField(blank=True, default="")
    error = models.TextField(blank=True, default="")
    requires_approval = models.BooleanField(default=False)
    approval_status = models.CharField(max_length=16, blank=True, default="")
    execution_log = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "agents_task"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "department", "status"]),
        ]

    def __str__(self) -> str:
        return self.title


class Goal(BaseModel):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        ON_TRACK = "on_track", "On track"
        AT_RISK = "at_risk", "At risk"
        BEHIND = "behind", "Behind"
        ACHIEVED = "achieved", "Achieved"

    class Category(models.TextChoices):
        STRATEGIC = "strategic", "Strategic"
        FINANCIAL = "financial", "Financial"
        SALES = "sales", "Sales"
        OPERATIONAL = "operational", "Operational"
        MARKETING = "marketing", "Marketing"
        PROJECT = "project", "Project"
        PEOPLE = "people", "People"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="goals"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=32, choices=Category.choices, default=Category.STRATEGIC)
    department = models.CharField(max_length=128, blank=True, default="")
    owner_agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name="goals"
    )
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_goals",
    )
    kpi = models.CharField(max_length=255, blank=True, default="")
    baseline_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    target_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    current_value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    unit = models.CharField(max_length=32, blank=True, default="")
    deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NOT_STARTED)
    progress = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "agents_goal"
        ordering = ("deadline", "-created_at")
        indexes = [models.Index(fields=["organization", "status", "category"])]

    def __str__(self) -> str:
        return self.title


class AgentRun(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="runs")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_runs",
    )
    input = models.TextField()
    output = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=32, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    tokens_used = models.PositiveIntegerField(default=0)
    citations = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "agents_agent_run"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.agent_id}:{self.status}"


class AgentMemory(BaseModel):
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="memories")
    key = models.CharField(max_length=255)
    value = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "agents_agent_memory"
        unique_together = (("agent", "key"),)
        ordering = ("key",)

    def __str__(self) -> str:
        return f"{self.agent_id}:{self.key}"


class AIActivity(BaseModel):
    """Immutable-style activity trail for AI Command Center instructions."""

    class Mode(models.TextChoices):
        ASK = "ask", "Ask"
        ANALYZE = "analyze", "Analyze"
        CREATE = "create", "Create"
        EXECUTE = "execute", "Execute"
        AUTOMATE = "automate", "Automate"
        AUTO = "auto", "Auto"

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        AWAITING_APPROVAL = "awaiting_approval", "Awaiting approval"
        NEEDS_INFORMATION = "needs_information", "Needs information"
        FAILED = "failed", "Failed"
        REJECTED = "rejected", "Rejected"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="ai_activities"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_activities",
    )
    agent = models.ForeignKey(
        Agent, on_delete=models.SET_NULL, null=True, blank=True, related_name="activities"
    )
    task = models.ForeignKey(
        AgentTask, on_delete=models.SET_NULL, null=True, blank=True, related_name="activities"
    )
    mode = models.CharField(max_length=16, choices=Mode.choices, default=Mode.AUTO, db_index=True)
    instruction = models.TextField()
    summary = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.COMPLETED, db_index=True
    )
    tool = models.CharField(max_length=64, blank=True, default="")
    requires_approval = models.BooleanField(default=False)
    data_retrieved = models.JSONField(default=list, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "agents_ai_activity"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["organization", "created_at"]),
            models.Index(fields=["organization", "mode", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.mode}: {self.instruction[:60]}"
