from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.agents.infrastructure.dependencies import get_agent_service
from apps.agents.infrastructure.models import AgentTask, Goal
from apps.agents.interfaces.serializers.serializers import (
    AgentRunSerializer,
    AgentRunWriteSerializer,
    AgentSerializer,
    AgentUpdateSerializer,
    AgentWriteSerializer,
    AIActivitySerializer,
    CommandSerializer,
    GoalSerializer,
    GoalUpdateSerializer,
    GoalWriteSerializer,
    MemorySerializer,
    MemoryWriteSerializer,
    TaskSerializer,
    TaskUpdateSerializer,
    TaskWriteSerializer,
)
from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission


def _require_org(request: Request) -> UUID:
    org_id = request.query_params.get("organization_id")
    if not org_id and hasattr(request.data, "get"):
        org_id = request.data.get("organization_id")
    if not org_id:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(org_id))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


def _agent_brief(agent) -> dict | None:
    if agent is None:
        return None
    return {
        "id": str(agent.id),
        "name": agent.name,
        "job_title": agent.job_title,
        "department": agent.department,
        "type": agent.type,
    }


def _task_payload(task: AgentTask) -> dict:
    return {
        "id": task.id,
        "organization_id": task.organization_id,
        "agent": _agent_brief(task.agent),
        "parent_id": task.parent_id,
        "title": task.title,
        "description": task.description,
        "department": task.department,
        "priority": task.priority,
        "status": task.status,
        "progress": task.progress,
        "deadline": task.deadline,
        "requested_by_id": task.requested_by_id,
        "result": task.result,
        "error": task.error,
        "requires_approval": task.requires_approval,
        "approval_status": task.approval_status,
        "execution_log": task.execution_log or [],
        "metadata": task.metadata or {},
        "started_at": task.started_at,
        "completed_at": task.completed_at,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }


def _goal_payload(goal: Goal) -> dict:
    return {
        "id": goal.id,
        "organization_id": goal.organization_id,
        "title": goal.title,
        "description": goal.description,
        "category": goal.category,
        "department": goal.department,
        "owner_agent_id": goal.owner_agent_id,
        "owner_agent_name": goal.owner_agent.name if goal.owner_agent else None,
        "owner_user_id": goal.owner_user_id,
        "kpi": goal.kpi,
        "baseline_value": goal.baseline_value,
        "target_value": goal.target_value,
        "current_value": goal.current_value,
        "unit": goal.unit,
        "deadline": goal.deadline,
        "status": goal.status,
        "progress": goal.progress,
        "notes": goal.notes,
        "created_at": goal.created_at,
        "updated_at": goal.updated_at,
    }


class AgentCatalogView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        return Response(get_agent_service().catalog())


class AIEmployeeCatalogView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        return Response(get_agent_service().employee_catalog())


class AgentListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        agent_type = request.query_params.get("type")
        items = get_agent_service().list_agents(request.user.id, _require_org(request), agent_type)
        return Response(AgentSerializer(items, many=True).data)

    @extend_schema(request=AgentWriteSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = AgentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_agent_service().create_agent(request.user.id, org_id, data)
        return Response(AgentSerializer(item).data, status=status.HTTP_201_CREATED)


class AgentDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request, agent_id: UUID) -> Response:
        return Response(
            AgentSerializer(get_agent_service().get_agent(request.user.id, agent_id)).data
        )

    @extend_schema(request=AgentUpdateSerializer, tags=["agents"])
    def patch(self, request: Request, agent_id: UUID) -> Response:
        serializer = AgentUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = get_agent_service().update_agent(
            request.user.id, agent_id, serializer.validated_data
        )
        return Response(AgentSerializer(item).data)


class AgentRunView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=AgentRunWriteSerializer, tags=["agents"])
    def post(self, request: Request, agent_id: UUID) -> Response:
        serializer = AgentRunWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        run = get_agent_service().run_agent(
            request.user.id,
            agent_id,
            serializer.validated_data["message"],
            serializer.validated_data.get("context") or {},
        )
        return Response(AgentRunSerializer(run).data, status=status.HTTP_201_CREATED)


class AgentRunsListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request, agent_id: UUID) -> Response:
        runs = get_agent_service().list_runs(request.user.id, agent_id)
        return Response(AgentRunSerializer(runs, many=True).data)


# ── AI employees ──────────────────────────────────────────────


class EmployeeListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        items = get_agent_service().list_employees(
            request.user.id,
            _require_org(request),
            request.query_params.get("department"),
            request.query_params.get("status"),
        )
        return Response(AgentSerializer(items, many=True).data)

    @extend_schema(request=AgentWriteSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = AgentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        item = get_agent_service().create_employee(request.user.id, org_id, data)
        return Response(AgentSerializer(item).data, status=status.HTTP_201_CREATED)


class EmployeeSeedView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=CommandSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        data = request.data if hasattr(request.data, "get") else {}
        org_id = data.get("organization_id") or request.query_params.get("organization_id")
        if not org_id:
            raise ValidationError("organization_id is required.")
        items = get_agent_service().seed_employees(request.user.id, UUID(str(org_id)))
        return Response(AgentSerializer(items, many=True).data, status=status.HTTP_201_CREATED)


class EmployeeDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request, employee_id: UUID) -> Response:
        return Response(
            AgentSerializer(get_agent_service().get_agent(request.user.id, employee_id)).data
        )

    @extend_schema(request=AgentUpdateSerializer, tags=["agents"])
    def patch(self, request: Request, employee_id: UUID) -> Response:
        serializer = AgentUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        org_id = _require_org(request)
        item = get_agent_service().update_employee(
            request.user.id, org_id, employee_id, serializer.validated_data
        )
        return Response(AgentSerializer(item).data)


# ── Tasks ─────────────────────────────────────────────────────


class TaskListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        filters = {
            "status": request.query_params.get("status"),
            "department": request.query_params.get("department"),
            "agent_id": request.query_params.get("agent_id"),
        }
        items = get_agent_service().list_tasks(request.user.id, _require_org(request), filters)
        return Response(TaskSerializer([_task_payload(t) for t in items], many=True).data)

    @extend_schema(request=TaskWriteSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = TaskWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        task = get_agent_service().create_task(request.user.id, org_id, data)
        return Response(TaskSerializer(_task_payload(task)).data, status=status.HTTP_201_CREATED)


class TaskDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request, task_id: UUID) -> Response:
        task = get_agent_service().get_task(request.user.id, _require_org(request), task_id)
        return Response(TaskSerializer(_task_payload(task)).data)

    @extend_schema(request=TaskUpdateSerializer, tags=["agents"])
    def patch(self, request: Request, task_id: UUID) -> Response:
        serializer = TaskUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        task = get_agent_service().update_task(
            request.user.id, _require_org(request), task_id, serializer.validated_data
        )
        return Response(TaskSerializer(_task_payload(task)).data)


class TaskExecuteView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def post(self, request: Request, task_id: UUID) -> Response:
        task = get_agent_service().execute_task(request.user.id, _require_org(request), task_id)
        return Response(TaskSerializer(_task_payload(task)).data)


class TaskApproveView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def post(self, request: Request, task_id: UUID, decision: str) -> Response:
        task = get_agent_service().approve_task(
            request.user.id, _require_org(request), task_id, decision == "approve"
        )
        return Response(TaskSerializer(_task_payload(task)).data)


# ── Command center ────────────────────────────────────────────


class CommandView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=CommandSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = CommandSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        result = get_agent_service().command(
            request.user.id,
            org_id,
            data["message"],
            agent_id=data.get("agent_id"),
            department=data.get("department") or None,
            mode=data.get("mode") or "auto",
        )
        return Response(result, status=status.HTTP_201_CREATED)


class AIActivityListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        activities = get_agent_service().list_activity(
            request.user.id,
            _require_org(request),
            {
                "mode": request.query_params.get("mode"),
                "status": request.query_params.get("status"),
                "task_id": request.query_params.get("task_id") or None,
                "limit": request.query_params.get("limit"),
            },
        )
        payload = [
            {
                "id": item.id,
                "organization_id": item.organization_id,
                "actor_id": item.actor_id,
                "agent": (
                    {
                        "id": item.agent.id,
                        "name": item.agent.name,
                        "job_title": item.agent.job_title,
                        "department": item.agent.department,
                    }
                    if item.agent
                    else None
                ),
                "task_id": item.task_id,
                "mode": item.mode,
                "instruction": item.instruction,
                "summary": item.summary,
                "status": item.status,
                "tool": item.tool,
                "requires_approval": item.requires_approval,
                "data_retrieved": item.data_retrieved,
                "metadata": item.metadata,
                "created_at": item.created_at,
            }
            for item in activities
        ]
        return Response(AIActivitySerializer(payload, many=True).data)


# ── Goals ─────────────────────────────────────────────────────


class GoalListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        filters = {
            "category": request.query_params.get("category"),
            "status": request.query_params.get("status"),
        }
        goals = get_agent_service().list_goals(request.user.id, _require_org(request), filters)
        return Response(GoalSerializer([_goal_payload(g) for g in goals], many=True).data)

    @extend_schema(request=GoalWriteSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = GoalWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id")
        goal = get_agent_service().create_goal(request.user.id, org_id, data)
        return Response(GoalSerializer(_goal_payload(goal)).data, status=status.HTTP_201_CREATED)


class GoalDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=GoalUpdateSerializer, tags=["agents"])
    def patch(self, request: Request, goal_id: UUID) -> Response:
        serializer = GoalUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        goal = get_agent_service().update_goal(
            request.user.id, _require_org(request), goal_id, serializer.validated_data
        )
        return Response(GoalSerializer(_goal_payload(goal)).data)


# ── Performance ───────────────────────────────────────────────


class PerformanceView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        return Response(get_agent_service().performance(request.user.id, _require_org(request)))


# ── Memory ────────────────────────────────────────────────────


def _memory_payload(memory) -> dict:
    return {
        "id": memory.id,
        "organization_id": memory.agent.organization_id,
        "agent_id": memory.agent_id,
        "agent_name": memory.agent.name,
        "key": memory.key,
        "value": memory.value,
        "created_at": memory.created_at,
        "updated_at": memory.updated_at,
    }


class MemoryListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def get(self, request: Request) -> Response:
        agent_id = request.query_params.get("agent_id")
        memories = get_agent_service().list_memories(
            request.user.id,
            _require_org(request),
            UUID(str(agent_id)) if agent_id else None,
        )
        return Response(MemorySerializer([_memory_payload(m) for m in memories], many=True).data)

    @extend_schema(request=MemoryWriteSerializer, tags=["agents"])
    def post(self, request: Request) -> Response:
        serializer = MemoryWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        memory = get_agent_service().save_memory(
            request.user.id,
            data["organization_id"],
            data["agent_id"],
            data["key"],
            data["value"],
        )
        return Response(
            MemorySerializer(_memory_payload(memory)).data,
            status=status.HTTP_201_CREATED,
        )


class MemoryDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["agents"])
    def delete(self, request: Request, memory_id: UUID) -> Response:
        get_agent_service().delete_memory(request.user.id, _require_org(request), memory_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
