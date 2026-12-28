from __future__ import annotations

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.projects.infrastructure.dependencies import get_projects_service
from apps.projects.interfaces.serializers.serializers import (
    ProjectSerializer,
    ProjectTaskSerializer,
    ProjectTaskUpdateSerializer,
    ProjectTaskWriteSerializer,
    ProjectUpdateSerializer,
    ProjectWriteSerializer,
)


def _org(request: Request) -> UUID:
    value = request.query_params.get("organization_id")
    if not value and hasattr(request.data, "get"):
        value = request.data.get("organization_id")
    if not value:
        raise ValidationError("organization_id is required.")
    try:
        return UUID(str(value))
    except (TypeError, ValueError) as exc:
        raise ValidationError("organization_id must be a valid UUID.") from exc


class ProjectListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["projects"])
    def get(self, request: Request) -> Response:
        items = get_projects_service().list_projects(
            request.user.id,
            _org(request),
            {
                "status": request.query_params.get("status"),
                "priority": request.query_params.get("priority"),
            },
        )
        return Response(ProjectSerializer(items, many=True).data)

    @extend_schema(request=ProjectWriteSerializer, tags=["projects"])
    def post(self, request: Request) -> Response:
        serializer = ProjectWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        project = get_projects_service().create_project(request.user.id, org_id, data)
        return Response(ProjectSerializer(project).data, status=status.HTTP_201_CREATED)


class ProjectDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["projects"])
    def get(self, request: Request, project_id: UUID) -> Response:
        project = get_projects_service().get_project(request.user.id, _org(request), project_id)
        return Response(ProjectSerializer(project).data)

    @extend_schema(request=ProjectUpdateSerializer, tags=["projects"])
    def patch(self, request: Request, project_id: UUID) -> Response:
        serializer = ProjectUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        project = get_projects_service().update_project(
            request.user.id, _org(request), project_id, dict(serializer.validated_data)
        )
        return Response(ProjectSerializer(project).data)

    @extend_schema(tags=["projects"])
    def delete(self, request: Request, project_id: UUID) -> Response:
        get_projects_service().delete_project(request.user.id, _org(request), project_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectTaskListCreateView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["projects"])
    def get(self, request: Request) -> Response:
        items = get_projects_service().list_tasks(
            request.user.id,
            _org(request),
            {
                "project_id": request.query_params.get("project_id") or None,
                "status": request.query_params.get("status"),
                "assignee_id": request.query_params.get("assignee_id") or None,
            },
        )
        return Response(ProjectTaskSerializer(items, many=True).data)

    @extend_schema(request=ProjectTaskWriteSerializer, tags=["projects"])
    def post(self, request: Request) -> Response:
        serializer = ProjectTaskWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        org_id = data.pop("organization_id", None) or _org(request)
        task = get_projects_service().create_task(request.user.id, org_id, data)
        return Response(ProjectTaskSerializer(task).data, status=status.HTTP_201_CREATED)


class ProjectTaskDetailView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ProjectTaskUpdateSerializer, tags=["projects"])
    def patch(self, request: Request, task_id: UUID) -> Response:
        serializer = ProjectTaskUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        task = get_projects_service().update_task(
            request.user.id, _org(request), task_id, dict(serializer.validated_data)
        )
        return Response(ProjectTaskSerializer(task).data)

    @extend_schema(tags=["projects"])
    def delete(self, request: Request, task_id: UUID) -> Response:
        get_projects_service().delete_task(request.user.id, _org(request), task_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectsSummaryView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["projects"])
    def get(self, request: Request) -> Response:
        return Response(get_projects_service().summary(request.user.id, _org(request)))
