from __future__ import annotations

from rest_framework import serializers

AGENT_TYPES = [
    "sales",
    "marketing",
    "hr",
    "finance",
    "legal",
    "research",
    "support",
    "executive",
    "operations",
    "projects",
    "procurement",
    "administration",
    "finance_analyst",
    "audit",
]

AGENT_STATUSES = ["active", "paused", "archived"]


class AgentWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    type = serializers.ChoiceField(choices=AGENT_TYPES, required=False, default="executive")
    name = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    system_prompt = serializers.CharField(required=False, allow_blank=True, default="")
    tools = serializers.ListField(required=False, default=list)
    is_active = serializers.BooleanField(required=False, default=True)
    config = serializers.DictField(required=False, default=dict)
    # AI employee profile
    department = serializers.CharField(required=False, allow_blank=True, default="")
    job_title = serializers.CharField(required=False, allow_blank=True, default="")
    responsibilities = serializers.ListField(required=False, default=list)
    objectives = serializers.ListField(required=False, default=list)
    kpis = serializers.ListField(required=False, default=list)
    permissions = serializers.ListField(required=False, default=list)
    approval_authority = serializers.CharField(required=False, allow_blank=True, default="")
    work_schedule = serializers.CharField(required=False, allow_blank=True, default="")
    reporting_frequency = serializers.CharField(required=False, allow_blank=True, default="")
    performance_target = serializers.DictField(required=False, default=dict)
    supervisor_id = serializers.UUIDField(required=False, allow_null=True)
    onboarding_completed = serializers.BooleanField(required=False, default=False)
    status = serializers.ChoiceField(choices=AGENT_STATUSES, required=False, default="active")


class AgentUpdateSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=AGENT_TYPES, required=False)
    name = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    system_prompt = serializers.CharField(required=False, allow_blank=True)
    tools = serializers.ListField(required=False)
    is_active = serializers.BooleanField(required=False)
    config = serializers.DictField(required=False)
    department = serializers.CharField(required=False, allow_blank=True)
    job_title = serializers.CharField(required=False, allow_blank=True)
    responsibilities = serializers.ListField(required=False)
    objectives = serializers.ListField(required=False)
    kpis = serializers.ListField(required=False)
    permissions = serializers.ListField(required=False)
    approval_authority = serializers.CharField(required=False, allow_blank=True)
    work_schedule = serializers.CharField(required=False, allow_blank=True)
    reporting_frequency = serializers.CharField(required=False, allow_blank=True)
    performance_target = serializers.DictField(required=False)
    supervisor_id = serializers.UUIDField(required=False, allow_null=True)
    onboarding_completed = serializers.BooleanField(required=False)
    status = serializers.ChoiceField(choices=AGENT_STATUSES, required=False)
    avatar_color = serializers.CharField(required=False, allow_blank=True)


class AgentSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    type = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    system_prompt = serializers.CharField()
    tools = serializers.ListField()
    is_active = serializers.BooleanField()
    config = serializers.DictField()
    department = serializers.CharField()
    job_title = serializers.CharField()
    responsibilities = serializers.ListField()
    objectives = serializers.ListField()
    kpis = serializers.ListField()
    permissions = serializers.ListField()
    approval_authority = serializers.CharField()
    work_schedule = serializers.CharField()
    reporting_frequency = serializers.CharField()
    status = serializers.CharField()
    onboarding_completed = serializers.BooleanField()
    performance_target = serializers.DictField()
    avatar_color = serializers.CharField()
    supervisor_id = serializers.UUIDField(allow_null=True)
    hired_at = serializers.DateTimeField(allow_null=True)
    open_tasks = serializers.IntegerField()
    completed_tasks = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class AgentRunWriteSerializer(serializers.Serializer):
    message = serializers.CharField()
    context = serializers.DictField(required=False, default=dict)


class AgentRunSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    agent_id = serializers.UUIDField()
    user_id = serializers.UUIDField(allow_null=True)
    input = serializers.CharField()
    output = serializers.CharField()
    status = serializers.CharField()
    tokens_used = serializers.IntegerField()
    citations = serializers.ListField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


# ── Tasks ─────────────────────────────────────────────────────


class TaskWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    agent_id = serializers.UUIDField(required=False, allow_null=True)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    department = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(
        choices=["low", "normal", "high", "urgent"], required=False, default="normal"
    )
    deadline = serializers.DateTimeField(required=False, allow_null=True)
    requires_approval = serializers.BooleanField(required=False, default=False)
    execute = serializers.BooleanField(required=False, default=False)
    metadata = serializers.DictField(required=False, default=dict)


class TaskUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.ChoiceField(choices=["low", "normal", "high", "urgent"], required=False)
    status = serializers.CharField(required=False)
    progress = serializers.IntegerField(required=False, min_value=0, max_value=100)
    deadline = serializers.DateTimeField(required=False, allow_null=True)
    agent_id = serializers.UUIDField(required=False, allow_null=True)


class TaskSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    agent = serializers.DictField(allow_null=True)
    parent_id = serializers.UUIDField(allow_null=True)
    title = serializers.CharField()
    description = serializers.CharField()
    department = serializers.CharField()
    priority = serializers.CharField()
    status = serializers.CharField()
    progress = serializers.IntegerField()
    deadline = serializers.DateTimeField(allow_null=True)
    requested_by_id = serializers.UUIDField(allow_null=True)
    result = serializers.CharField()
    error = serializers.CharField()
    requires_approval = serializers.BooleanField()
    approval_status = serializers.CharField()
    execution_log = serializers.ListField()
    metadata = serializers.DictField()
    started_at = serializers.DateTimeField(allow_null=True)
    completed_at = serializers.DateTimeField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


# ── Command center ────────────────────────────────────────────


class CommandSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    message = serializers.CharField()
    agent_id = serializers.UUIDField(required=False, allow_null=True)
    department = serializers.CharField(required=False, allow_blank=True, default="")
    mode = serializers.ChoiceField(
        choices=["auto", "ask", "analyze", "create", "execute", "automate"],
        required=False,
        default="auto",
    )


class AIActivitySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    actor_id = serializers.UUIDField(allow_null=True)
    agent = serializers.DictField(allow_null=True)
    task_id = serializers.UUIDField(allow_null=True)
    mode = serializers.CharField()
    instruction = serializers.CharField()
    summary = serializers.CharField()
    status = serializers.CharField()
    tool = serializers.CharField()
    requires_approval = serializers.BooleanField()
    data_retrieved = serializers.ListField()
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()


# ── Goals ─────────────────────────────────────────────────────


class GoalWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.ChoiceField(
        choices=[
            "strategic",
            "financial",
            "sales",
            "operational",
            "marketing",
            "project",
            "people",
        ],
        required=False,
        default="strategic",
    )
    department = serializers.CharField(required=False, allow_blank=True, default="")
    owner_agent_id = serializers.UUIDField(required=False, allow_null=True)
    owner_user_id = serializers.UUIDField(required=False, allow_null=True)
    kpi = serializers.CharField(required=False, allow_blank=True, default="")
    baseline_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    target_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    current_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    unit = serializers.CharField(required=False, allow_blank=True, default="")
    deadline = serializers.DateField(required=False, allow_null=True)
    status = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class GoalUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False)
    department = serializers.CharField(required=False, allow_blank=True)
    owner_agent_id = serializers.UUIDField(required=False, allow_null=True)
    kpi = serializers.CharField(required=False, allow_blank=True)
    baseline_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    target_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    unit = serializers.CharField(required=False, allow_blank=True)
    deadline = serializers.DateField(required=False, allow_null=True)
    status = serializers.CharField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class MemoryWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    agent_id = serializers.UUIDField()
    key = serializers.CharField(max_length=255)
    value = serializers.JSONField()


class MemorySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    agent_id = serializers.UUIDField()
    agent_name = serializers.CharField()
    key = serializers.CharField()
    value = serializers.JSONField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class GoalSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    title = serializers.CharField()
    description = serializers.CharField()
    category = serializers.CharField()
    department = serializers.CharField()
    owner_agent_id = serializers.UUIDField(allow_null=True)
    owner_agent_name = serializers.CharField(allow_null=True)
    owner_user_id = serializers.UUIDField(allow_null=True)
    kpi = serializers.CharField()
    baseline_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    target_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    unit = serializers.CharField()
    deadline = serializers.DateField(allow_null=True)
    status = serializers.CharField()
    progress = serializers.IntegerField()
    notes = serializers.CharField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
