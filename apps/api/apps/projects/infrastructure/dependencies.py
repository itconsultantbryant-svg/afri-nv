from __future__ import annotations

from apps.organizations.infrastructure.repositories import DjangoMembershipRepository
from apps.projects.application.services import ProjectsService


def get_projects_service() -> ProjectsService:
    return ProjectsService(membership_repository=DjangoMembershipRepository())
