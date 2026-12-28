"""Compliance & governance application service."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from django.utils import timezone

from apps.compliance.infrastructure.models import ComplianceRecord
from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.organizations.domain.repositories import AbstractMembershipRepository

_WRITER_ROLES = frozenset({"owner", "admin", "member"})
_FIELDS = {
    "title",
    "description",
    "category",
    "status",
    "risk_level",
    "owner_name",
    "reference",
    "due_date",
    "review_date",
    "completed_at",
    "evidence_notes",
    "metadata",
}


class ComplianceService:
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
            raise PermissionDeniedError("Your role cannot modify compliance records.")
        return role

    def list_records(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[ComplianceRecord]:
        self._require_member(actor_id, organization_id)
        qs = ComplianceRecord.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("risk_level"):
            qs = qs.filter(risk_level=filters["risk_level"])
        return list(qs[:300])

    def get_record(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID
    ) -> ComplianceRecord:
        self._require_member(actor_id, organization_id)
        record = ComplianceRecord.objects.filter(
            pk=record_id, organization_id=organization_id
        ).first()
        if record is None:
            raise NotFoundError("Compliance record not found.")
        return record

    def create_record(self, actor_id: UUID, organization_id: UUID, data: dict) -> ComplianceRecord:
        self._require_writer(actor_id, organization_id)
        if not str(data.get("title", "")).strip():
            raise ValidationError("Record title is required.")
        payload = {k: data[k] for k in _FIELDS if k in data and data[k] is not None}
        return ComplianceRecord.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_record(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> ComplianceRecord:
        self._require_writer(actor_id, organization_id)
        record = self.get_record(actor_id, organization_id, record_id)
        for key in _FIELDS:
            if key in data:
                setattr(record, key, data[key] if data[key] is not None else "")
        if (
            "status" in data
            and data["status"]
            in {ComplianceRecord.Status.COMPLIANT, ComplianceRecord.Status.CLOSED}
            and "completed_at" not in data
        ):
            record.completed_at = timezone.now()
        record.save()
        return record

    def delete_record(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        record = self.get_record(actor_id, organization_id, record_id)
        record.delete()

    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        today = timezone.localdate()
        records = ComplianceRecord.objects.filter(organization_id=organization_id)
        open_statuses = [
            ComplianceRecord.Status.OPEN,
            ComplianceRecord.Status.IN_PROGRESS,
            ComplianceRecord.Status.NON_COMPLIANT,
        ]
        return {
            "total": records.count(),
            "open": records.filter(status__in=open_statuses).count(),
            "overdue": records.filter(due_date__lt=today)
            .exclude(
                status__in=[
                    ComplianceRecord.Status.COMPLIANT,
                    ComplianceRecord.Status.CLOSED,
                ]
            )
            .count(),
            "due_soon": records.filter(
                due_date__gte=today, due_date__lte=today + timedelta(days=30)
            )
            .exclude(
                status__in=[
                    ComplianceRecord.Status.COMPLIANT,
                    ComplianceRecord.Status.CLOSED,
                ]
            )
            .count(),
            "high_risk": records.filter(
                risk_level__in=[
                    ComplianceRecord.RiskLevel.HIGH,
                    ComplianceRecord.RiskLevel.CRITICAL,
                ]
            )
            .exclude(status__in=[ComplianceRecord.Status.CLOSED])
            .count(),
            "policies": records.filter(category=ComplianceRecord.Category.POLICY).count(),
            "licenses": records.filter(category=ComplianceRecord.Category.LICENSE).count(),
        }
