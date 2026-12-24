"""Security application services."""

import logging
from typing import Any
from uuid import UUID

from django.conf import settings
from django.utils import timezone

from apps.organizations.domain.entities import MembershipRole
from apps.organizations.domain.exceptions import NotOrganizationMemberError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.security.domain.exceptions import SecurityAccessDeniedError
from apps.security.infrastructure.models import AuditLog, BackupRecord

logger = logging.getLogger("apps.security")


class SecurityService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    def log_event(
        self,
        *,
        action: str,
        actor_id: UUID | None = None,
        organization_id: UUID | None = None,
        resource_type: str = "",
        resource_id: str = "",
        ip: str | None = None,
        user_agent: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        return AuditLog.objects.create(
            actor_id=actor_id,
            organization_id=organization_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip=ip,
            user_agent=user_agent or "",
            metadata=metadata or {},
        )

    def list_audit_logs(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_owner_or_admin(actor_id, organization_id)
        return [
            {
                "id": str(a.id),
                "actor_id": str(a.actor_id) if a.actor_id else None,
                "organization_id": str(a.organization_id) if a.organization_id else None,
                "action": a.action,
                "resource_type": a.resource_type,
                "resource_id": a.resource_id,
                "ip": a.ip,
                "user_agent": a.user_agent,
                "metadata": a.metadata or {},
                "created_at": a.created_at,
            }
            for a in AuditLog.objects.filter(organization_id=organization_id)[:200]
        ]

    def list_backups(self, actor_id: UUID) -> list[dict]:
        from apps.accounts.infrastructure.models import User

        actor = User.objects.filter(pk=actor_id).first()
        queryset = BackupRecord.objects.all()
        if actor is None or not (actor.is_staff or actor.is_superuser):
            queryset = queryset.filter(triggered_by_id=actor_id)
        return [
            {
                "id": str(record.id),
                "status": record.status,
                "location": record.location,
                "triggered_by_id": str(record.triggered_by_id) if record.triggered_by_id else None,
                "created_at": record.created_at,
                "completed_at": record.completed_at,
            }
            for record in queryset.order_by("-created_at")[:50]
        ]

    def trigger_backup(self, actor_id: UUID) -> dict:
        record = BackupRecord.objects.create(
            status="queued",
            triggered_by_id=actor_id,
            metadata={"source": "api"},
        )
        try:
            from infrastructure.celery.tasks import run_security_backup

            run_security_backup.delay(str(record.id))
        except Exception:
            # No worker/broker: run inline so the caller gets the real outcome.
            self.complete_backup(str(record.id))
        record.refresh_from_db()
        self.log_event(
            action="backup.triggered",
            actor_id=actor_id,
            resource_type="backup",
            resource_id=str(record.id),
            metadata={"status": record.status},
        )
        return {"id": str(record.id), "status": record.status}

    def complete_backup(self, backup_id: str) -> dict:
        """Run a real pg_dump backup and record the outcome.

        A failed dump is recorded as failed (never reported as a fake success).
        """
        try:
            record = BackupRecord.objects.get(pk=backup_id)
        except BackupRecord.DoesNotExist:
            return {"id": backup_id, "status": "missing"}

        from infrastructure.backup import run_database_backup

        record.status = "running"
        record.save(update_fields=["status", "updated_at"])
        try:
            result = run_database_backup()
        except Exception as exc:
            logger.exception("database_backup_failed", extra={"backup_id": backup_id})
            record.status = "failed"
            record.location = ""
            record.completed_at = timezone.now()
            record.metadata = {
                **(record.metadata or {}),
                "error": str(exc)[:500],
            }
            record.save()
            return {
                "id": str(record.id),
                "status": record.status,
                "error": str(exc)[:500],
            }

        record.status = "completed"
        record.location = result["path"]
        record.completed_at = timezone.now()
        record.metadata = {
            **(record.metadata or {}),
            "source": "api",
            "filename": result["filename"],
            "size_bytes": result["size_bytes"],
            "sha256": result["sha256"],
            "duration_ms": result["duration_ms"],
        }
        record.save()
        return {
            "id": str(record.id),
            "status": record.status,
            "location": record.location,
            "sha256": result["sha256"],
            "size_bytes": result["size_bytes"],
        }

    def status(self) -> dict:
        last = BackupRecord.objects.filter(status="completed").order_by("-completed_at").first()
        return {
            "encryption_enabled": True,
            "sentry_configured": bool(getattr(settings, "SENTRY_DSN", "")),
            "rate_limit": {
                "enabled": True,
                "requests_per_minute": getattr(settings, "RATE_LIMIT_PER_MINUTE", 100),
            },
            "last_backup": {
                "id": str(last.id) if last else None,
                "completed_at": last.completed_at if last else None,
                "location": last.location if last else None,
            },
            "rbac": {
                "org_roles": ["owner", "admin", "member"],
                "staff": "IsAdminUser for /api/v1/admin/",
            },
        }

    def _require_owner_or_admin(self, user_id: UUID, organization_id: UUID) -> None:
        membership = self._memberships.get(user_id, organization_id)
        if membership is None:
            raise NotOrganizationMemberError()
        if membership.role not in {MembershipRole.OWNER, MembershipRole.ADMIN}:
            raise SecurityAccessDeniedError()
