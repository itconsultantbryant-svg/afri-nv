from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class AgentDTO:
    id: UUID
    organization_id: UUID
    type: str
    name: str
    description: str
    system_prompt: str
    tools: list
    is_active: bool
    config: dict
    created_at: datetime
    updated_at: datetime
    department: str = ""
    job_title: str = ""
    responsibilities: list | None = None
    objectives: list | None = None
    kpis: list | None = None
    permissions: list | None = None
    approval_authority: str = ""
    work_schedule: str = ""
    reporting_frequency: str = ""
    status: str = "active"
    onboarding_completed: bool = True
    performance_target: dict | None = None
    avatar_color: str = ""
    supervisor_id: UUID | None = None
    hired_at: datetime | None = None
    open_tasks: int = 0
    completed_tasks: int = 0


@dataclass(slots=True)
class AgentRunDTO:
    id: UUID
    agent_id: UUID
    user_id: UUID | None
    input: str
    output: str
    status: str
    tokens_used: int
    citations: list
    created_at: datetime
    updated_at: datetime
