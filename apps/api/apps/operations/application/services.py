"""Business Operations application service."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from uuid import UUID

from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.operations.infrastructure.models import (
    Asset,
    BusinessObjective,
    Contract,
    Department,
    SoftwareLicense,
)
from apps.organizations.domain.repositories import AbstractMembershipRepository

_WRITER_ROLES = frozenset({"owner", "admin", "member"})

_DEPARTMENT_FIELDS = {
    "name",
    "code",
    "description",
    "manager_name",
    "cost_center",
    "status",
    "metadata",
}
_ASSET_FIELDS = {
    "name",
    "asset_tag",
    "category",
    "status",
    "description",
    "location",
    "assigned_to_name",
    "serial_number",
    "purchase_date",
    "purchase_cost",
    "current_value",
    "currency",
    "warranty_until",
    "notes",
    "metadata",
}
_LICENSE_FIELDS = {
    "name",
    "vendor",
    "license_key",
    "seats_total",
    "seats_used",
    "cost",
    "currency",
    "billing_cycle",
    "renewal_date",
    "owner_name",
    "status",
    "notes",
    "metadata",
}
_CONTRACT_FIELDS = {
    "title",
    "counterparty",
    "contract_type",
    "status",
    "start_date",
    "end_date",
    "renewal_date",
    "value_amount",
    "currency",
    "owner_name",
    "notes",
    "metadata",
}
_OBJECTIVE_FIELDS = {
    "title",
    "description",
    "department",
    "owner_name",
    "period",
    "metric_name",
    "target_value",
    "current_value",
    "unit",
    "progress",
    "status",
    "due_date",
    "metadata",
}

_STATUS_ALIASES: dict[str, str] = {
    "pending": "pending",
    "in progress": "in_progress",
    "on track": "on_track",
    "at risk": "at_risk",
    "not started": "not_started",
}


class OperationsService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    # ── Membership guards ──────────────────────────────────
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
            raise PermissionDeniedError("Your role cannot modify business operations records.")
        return role

    @staticmethod
    def _clean_payload(data: dict, fields: set[str]) -> dict:
        payload: dict = {}
        for key in fields:
            if key not in data:
                continue
            value = data[key]
            if value is None:
                if key in {"metadata"}:
                    value = {}
                elif key.endswith("_date") or key in {"warranty_until", "renewal_date", "due_date"}:
                    value = None
                else:
                    continue
            if key in {"metadata"} and not isinstance(value, dict):
                raise ValidationError("Metadata must be an object.")
            payload[key] = value
        return payload

    @staticmethod
    def _money(value: object, label: str) -> Decimal:
        try:
            amount = Decimal(str(value or 0))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValidationError(f"{label} must be a valid amount.") from exc
        if amount < 0:
            raise ValidationError(f"{label} cannot be negative.")
        return amount.quantize(Decimal("0.01"))

    # ── Departments ────────────────────────────────────────
    def list_departments(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[Department]:
        self._require_member(actor_id, organization_id)
        qs = Department.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs[:300])

    def get_department(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> Department:
        self._require_member(actor_id, organization_id)
        record = Department.objects.filter(pk=record_id, organization_id=organization_id).first()
        if record is None:
            raise NotFoundError("Department not found.")
        return record

    def create_department(self, actor_id: UUID, organization_id: UUID, data: dict) -> Department:
        self._require_writer(actor_id, organization_id)
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValidationError("Department name is required.")
        payload = self._clean_payload(data, _DEPARTMENT_FIELDS)
        payload["name"] = name
        return Department.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_department(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> Department:
        self._require_writer(actor_id, organization_id)
        record = self.get_department(actor_id, organization_id, record_id)
        payload = self._clean_payload(data, _DEPARTMENT_FIELDS)
        if "name" in payload and not str(payload["name"]).strip():
            raise ValidationError("Department name is required.")
        for key, value in payload.items():
            setattr(
                record, key, value.strip() if isinstance(value, str) and key == "name" else value
            )
        record.save()
        return record

    def delete_department(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        self.get_department(actor_id, organization_id, record_id).delete()

    # ── Assets ─────────────────────────────────────────────
    def list_assets(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[Asset]:
        self._require_member(actor_id, organization_id)
        qs = Asset.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("category"):
            qs = qs.filter(category=filters["category"])
        return list(qs[:500])

    def get_asset(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> Asset:
        self._require_member(actor_id, organization_id)
        record = Asset.objects.filter(pk=record_id, organization_id=organization_id).first()
        if record is None:
            raise NotFoundError("Asset not found.")
        return record

    def create_asset(self, actor_id: UUID, organization_id: UUID, data: dict) -> Asset:
        self._require_writer(actor_id, organization_id)
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValidationError("Asset name is required.")
        asset_tag = str(data.get("asset_tag", "")).strip()
        if not asset_tag:
            count = Asset.objects.filter(organization_id=organization_id).count()
            asset_tag = f"AST-{count + 1:04d}"
            while Asset.objects.filter(
                organization_id=organization_id, asset_tag=asset_tag
            ).exists():
                count += 1
                asset_tag = f"AST-{count + 1:04d}"
        if Asset.objects.filter(organization_id=organization_id, asset_tag=asset_tag).exists():
            raise ValidationError("An asset with this tag already exists.")
        payload = self._clean_payload(data, _ASSET_FIELDS)
        payload["name"] = name
        payload["asset_tag"] = asset_tag
        if "purchase_cost" in payload:
            payload["purchase_cost"] = self._money(payload["purchase_cost"], "Purchase cost")
        if "current_value" in payload:
            payload["current_value"] = self._money(payload["current_value"], "Current value")
        return Asset.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_asset(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> Asset:
        self._require_writer(actor_id, organization_id)
        record = self.get_asset(actor_id, organization_id, record_id)
        payload = self._clean_payload(data, _ASSET_FIELDS)
        if "purchase_cost" in payload:
            payload["purchase_cost"] = self._money(payload["purchase_cost"], "Purchase cost")
        if "current_value" in payload:
            payload["current_value"] = self._money(payload["current_value"], "Current value")
        if "asset_tag" in payload:
            tag = str(payload["asset_tag"]).strip()
            if not tag:
                raise ValidationError("Asset tag cannot be blank.")
            exists = Asset.objects.filter(organization_id=organization_id, asset_tag=tag).exclude(
                pk=record.pk
            )
            if exists.exists():
                raise ValidationError("An asset with this tag already exists.")
            payload["asset_tag"] = tag
        for key, value in payload.items():
            setattr(record, key, value)
        record.save()
        return record

    def delete_asset(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        self.get_asset(actor_id, organization_id, record_id).delete()

    # ── Software licenses ──────────────────────────────────
    def list_licenses(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[SoftwareLicense]:
        self._require_member(actor_id, organization_id)
        qs = SoftwareLicense.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        return list(qs[:300])

    def get_license(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID
    ) -> SoftwareLicense:
        self._require_member(actor_id, organization_id)
        record = SoftwareLicense.objects.filter(
            pk=record_id, organization_id=organization_id
        ).first()
        if record is None:
            raise NotFoundError("Software license not found.")
        return record

    def create_license(self, actor_id: UUID, organization_id: UUID, data: dict) -> SoftwareLicense:
        self._require_writer(actor_id, organization_id)
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValidationError("License name is required.")
        payload = self._clean_payload(data, _LICENSE_FIELDS)
        payload["name"] = name
        for key, label in (("seats_total", "Total seats"), ("seats_used", "Used seats")):
            if key in payload:
                try:
                    value = int(payload[key])
                except (TypeError, ValueError) as exc:
                    raise ValidationError(f"{label} must be a whole number.") from exc
                if value < 0:
                    raise ValidationError(f"{label} cannot be negative.")
                payload[key] = value
        if "cost" in payload:
            payload["cost"] = self._money(payload["cost"], "License cost")
        if int(payload.get("seats_used", 0)) > int(payload.get("seats_total", 0)) and payload.get(
            "seats_total"
        ):
            raise ValidationError("Used seats cannot exceed total seats.")
        return SoftwareLicense.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_license(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> SoftwareLicense:
        self._require_writer(actor_id, organization_id)
        record = self.get_license(actor_id, organization_id, record_id)
        payload = self._clean_payload(data, _LICENSE_FIELDS)
        for key, label in (("seats_total", "Total seats"), ("seats_used", "Used seats")):
            if key in payload:
                try:
                    value = int(payload[key])
                except (TypeError, ValueError) as exc:
                    raise ValidationError(f"{label} must be a whole number.") from exc
                if value < 0:
                    raise ValidationError(f"{label} cannot be negative.")
                payload[key] = value
        if "cost" in payload:
            payload["cost"] = self._money(payload["cost"], "License cost")
        seats_total = int(payload.get("seats_total", record.seats_total))
        seats_used = int(payload.get("seats_used", record.seats_used))
        if seats_total and seats_used > seats_total:
            raise ValidationError("Used seats cannot exceed total seats.")
        for key, value in payload.items():
            setattr(record, key, value)
        record.save()
        return record

    def delete_license(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        self.get_license(actor_id, organization_id, record_id).delete()

    # ── Contracts ──────────────────────────────────────────
    def list_contracts(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[Contract]:
        self._require_member(actor_id, organization_id)
        qs = Contract.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("contract_type"):
            qs = qs.filter(contract_type=filters["contract_type"])
        return list(qs[:300])

    def get_contract(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> Contract:
        self._require_member(actor_id, organization_id)
        record = Contract.objects.filter(pk=record_id, organization_id=organization_id).first()
        if record is None:
            raise NotFoundError("Contract not found.")
        return record

    def create_contract(self, actor_id: UUID, organization_id: UUID, data: dict) -> Contract:
        self._require_writer(actor_id, organization_id)
        title = str(data.get("title", "")).strip()
        counterparty = str(data.get("counterparty", "")).strip()
        if not title or not counterparty:
            raise ValidationError("Contract title and counterparty are required.")
        start = data.get("start_date")
        end = data.get("end_date")
        if start and end and isinstance(start, date) and isinstance(end, date) and end < start:
            raise ValidationError("Contract end date cannot be before start date.")
        payload = self._clean_payload(data, _CONTRACT_FIELDS)
        payload["title"] = title
        payload["counterparty"] = counterparty
        if "value_amount" in payload:
            payload["value_amount"] = self._money(payload["value_amount"], "Contract value")
        return Contract.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_contract(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> Contract:
        self._require_writer(actor_id, organization_id)
        record = self.get_contract(actor_id, organization_id, record_id)
        payload = self._clean_payload(data, _CONTRACT_FIELDS)
        if "value_amount" in payload:
            payload["value_amount"] = self._money(payload["value_amount"], "Contract value")
        start = payload.get("start_date", record.start_date)
        end = payload.get("end_date", record.end_date)
        if start and end and isinstance(start, date) and isinstance(end, date) and end < start:
            raise ValidationError("Contract end date cannot be before start date.")
        for key, value in payload.items():
            setattr(record, key, value)
        record.save()
        return record

    def delete_contract(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        self.get_contract(actor_id, organization_id, record_id).delete()

    # ── Objectives ─────────────────────────────────────────
    def list_objectives(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[BusinessObjective]:
        self._require_member(actor_id, organization_id)
        qs = BusinessObjective.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("department"):
            qs = qs.filter(department__iexact=filters["department"])
        return list(qs[:300])

    def get_objective(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID
    ) -> BusinessObjective:
        self._require_member(actor_id, organization_id)
        record = BusinessObjective.objects.filter(
            pk=record_id, organization_id=organization_id
        ).first()
        if record is None:
            raise NotFoundError("Business objective not found.")
        return record

    @staticmethod
    def _objective_progress(payload: dict, target: Decimal, current: Decimal) -> tuple[int, str]:
        if "progress" in payload and payload["progress"] is not None:
            try:
                progress = max(0, min(100, int(payload["progress"])))
            except (TypeError, ValueError) as exc:
                raise ValidationError("Progress must be a number between 0 and 100.") from exc
        elif target > 0:
            progress = int(max(0, min(100, (current / target) * 100)))
        else:
            progress = 0
        status = str(payload.get("status") or "").strip()
        if not status:
            if progress >= 100:
                status = BusinessObjective.Status.ACHIEVED
            elif progress > 0:
                status = BusinessObjective.Status.ON_TRACK
            else:
                status = BusinessObjective.Status.NOT_STARTED
        return progress, status

    def create_objective(
        self, actor_id: UUID, organization_id: UUID, data: dict
    ) -> BusinessObjective:
        self._require_writer(actor_id, organization_id)
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValidationError("Objective title is required.")
        payload = self._clean_payload(data, _OBJECTIVE_FIELDS)
        payload["title"] = title
        target = self._money(data.get("target_value"), "Target value")
        current = self._money(data.get("current_value"), "Current value")
        payload["target_value"] = target
        payload["current_value"] = current
        progress, status = self._objective_progress(payload, target, current)
        payload["progress"] = progress
        payload["status"] = status
        return BusinessObjective.objects.create(
            organization_id=organization_id, created_by_id=actor_id, **payload
        )

    def update_objective(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, data: dict
    ) -> BusinessObjective:
        self._require_writer(actor_id, organization_id)
        record = self.get_objective(actor_id, organization_id, record_id)
        payload = self._clean_payload(data, _OBJECTIVE_FIELDS)
        target = self._money(payload.get("target_value", record.target_value), "Target value")
        current = self._money(payload.get("current_value", record.current_value), "Current value")
        payload["target_value"] = target
        payload["current_value"] = current
        progress, status = self._objective_progress(payload, target, current)
        payload["progress"] = progress
        payload["status"] = status
        for key, value in payload.items():
            setattr(record, key, value)
        record.save()
        return record

    def delete_objective(self, actor_id: UUID, organization_id: UUID, record_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        self.get_objective(actor_id, organization_id, record_id).delete()

    # ── Summary ────────────────────────────────────────────
    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        today = timezone.localdate()
        horizon = today + timedelta(days=30)
        assets = Asset.objects.filter(organization_id=organization_id)
        licenses = SoftwareLicense.objects.filter(organization_id=organization_id)
        contracts = Contract.objects.filter(organization_id=organization_id)
        objectives = BusinessObjective.objects.filter(organization_id=organization_id)
        active_assets = assets.exclude(status=Asset.Status.RETIRED)
        asset_value = sum(
            (asset.current_value or Decimal("0.00") for asset in active_assets),
            Decimal("0.00"),
        )
        used_seats = sum((lic.seats_used for lic in licenses), 0)
        total_seats = sum((lic.seats_total for lic in licenses), 0)
        objective_rows = list(objectives)
        avg_progress = (
            round(sum(o.progress for o in objective_rows) / len(objective_rows), 1)
            if objective_rows
            else 0.0
        )
        return {
            "departments": Department.objects.filter(organization_id=organization_id).count(),
            "active_departments": Department.objects.filter(
                organization_id=organization_id, status=Department.Status.ACTIVE
            ).count(),
            "assets": assets.count(),
            "active_assets": active_assets.count(),
            "asset_value": str(asset_value.quantize(Decimal("0.01"))),
            "maintenance_assets": assets.filter(status=Asset.Status.IN_MAINTENANCE).count(),
            "licenses": licenses.count(),
            "license_seats_total": total_seats,
            "license_seats_used": used_seats,
            "licenses_renewing_30d": licenses.filter(
                renewal_date__gte=today, renewal_date__lte=horizon
            )
            .exclude(status__in=[SoftwareLicense.Status.CANCELLED, SoftwareLicense.Status.EXPIRED])
            .count(),
            "contracts": contracts.count(),
            "active_contracts": contracts.filter(status=Contract.Status.ACTIVE).count(),
            "contracts_expiring_60d": contracts.filter(
                end_date__gte=today, end_date__lte=today + timedelta(days=60)
            )
            .exclude(status__in=[Contract.Status.EXPIRED, Contract.Status.TERMINATED])
            .count(),
            "objectives": objectives.count(),
            "objectives_achieved": objectives.filter(
                status=BusinessObjective.Status.ACHIEVED
            ).count(),
            "objectives_at_risk": objectives.filter(
                status__in=[BusinessObjective.Status.AT_RISK, BusinessObjective.Status.BEHIND]
            ).count(),
            "average_objective_progress": avg_progress,
        }
