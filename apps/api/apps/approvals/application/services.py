"""Unified approvals center across finance, HR, procurement, and AI actions."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from apps.core.domain.exceptions import (
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from apps.organizations.domain.repositories import AbstractMembershipRepository

_APPROVER_ROLES = frozenset({"owner", "admin", "approver"})
_SOURCES = frozenset({"finance", "hr", "procurement", "ai"})

_STATUS_MAP = {
    "pending": "pending",
    "approved": "approved",
    "rejected": "rejected",
    "cancelled": "cancelled",
    "draft": "pending",
}


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _user_brief(user) -> dict | None:
    if user is None:
        return None
    return {
        "id": str(user.id),
        "email": getattr(user, "email", "") or "",
        "name": getattr(user, "full_name", "") or getattr(user, "email", "") or "",
    }


def _normalize_status(raw: str) -> str:
    return _STATUS_MAP.get(str(raw or "").lower(), str(raw or "").lower())


class ApprovalCenterService:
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

    def _require_approver(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in _APPROVER_ROLES:
            raise PermissionDeniedError("Your role cannot decide approval requests.")
        return role

    # ── Aggregation ────────────────────────────────────────
    def list_items(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        status: str | None = None,
        source: str | None = None,
    ) -> list[dict]:
        self._require_member(actor_id, organization_id)
        if source and source not in _SOURCES:
            raise ValidationError("Unsupported approval source.")
        items: list[dict] = []
        if not source or source == "finance":
            items.extend(self._finance_items(organization_id))
        if not source or source == "hr":
            items.extend(self._hr_items(organization_id))
        if not source or source == "procurement":
            items.extend(self._procurement_items(organization_id))
        if not source or source == "ai":
            items.extend(self._ai_items(organization_id))
        if status:
            wanted = _normalize_status(status)
            items = [item for item in items if item["status"] == wanted]
        items.sort(key=lambda item: item.get("requested_at") or "", reverse=True)
        return items

    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        items = self.list_items(actor_id, organization_id)
        pending = [item for item in items if item["status"] == "pending"]
        by_source = dict.fromkeys(sorted(_SOURCES), 0)
        pending_by_source = dict.fromkeys(sorted(_SOURCES), 0)
        for item in items:
            by_source[item["source"]] = by_source.get(item["source"], 0) + 1
        for item in pending:
            pending_by_source[item["source"]] = pending_by_source.get(item["source"], 0) + 1
        return {
            "total": len(items),
            "pending": len(pending),
            "approved": sum(1 for item in items if item["status"] == "approved"),
            "rejected": sum(1 for item in items if item["status"] == "rejected"),
            "by_source": by_source,
            "pending_by_source": pending_by_source,
        }

    def _finance_items(self, organization_id: UUID) -> list[dict]:
        from apps.finance.infrastructure.models import ApprovalRequest

        qs = ApprovalRequest.objects.filter(organization_id=organization_id).select_related(
            "requested_by", "decided_by"
        )
        return [
            {
                "id": f"finance:{record.id}",
                "source": "finance",
                "source_id": str(record.id),
                "entity_type": record.entity_type,
                "entity_id": str(record.entity_id),
                "action": record.action,
                "title": record.title,
                "description": record.description,
                "amount": str(record.amount),
                "currency": record.currency,
                "status": _normalize_status(record.status),
                "requested_by": _user_brief(record.requested_by),
                "requested_at": _iso(record.created_at),
                "decided_by": _user_brief(record.decided_by),
                "decided_at": _iso(record.decided_at),
                "decision_notes": record.decision_notes or "",
                "metadata": record.metadata or {},
            }
            for record in qs[:500]
        ]

    def _hr_items(self, organization_id: UUID) -> list[dict]:
        from apps.hr.infrastructure.models import LeaveRequest

        qs = LeaveRequest.objects.filter(organization_id=organization_id).select_related(
            "employee", "requested_by", "decided_by"
        )
        items = []
        for record in qs[:500]:
            employee_name = (
                f"{record.employee.first_name} {record.employee.last_name}".strip()
                if record.employee
                else "Employee"
            )
            items.append(
                {
                    "id": f"hr:{record.id}",
                    "source": "hr",
                    "source_id": str(record.id),
                    "entity_type": "leave_request",
                    "entity_id": str(record.id),
                    "action": "approve_leave",
                    "title": f"{record.get_leave_type_display()} — {employee_name}",
                    "description": record.reason
                    or (f"{record.start_date} to {record.end_date} ({record.days} days)"),
                    "amount": None,
                    "currency": None,
                    "status": _normalize_status(record.status),
                    "requested_by": _user_brief(record.requested_by),
                    "requested_at": _iso(record.created_at or record.start_date),
                    "decided_by": _user_brief(record.decided_by),
                    "decided_at": _iso(record.decided_at),
                    "decision_notes": record.decision_notes or "",
                    "metadata": {
                        "employee_name": employee_name,
                        "leave_type": record.leave_type,
                        "start_date": str(record.start_date),
                        "end_date": str(record.end_date),
                        "days": str(record.days),
                    },
                }
            )
        return items

    def _procurement_items(self, organization_id: UUID) -> list[dict]:
        from apps.procurement.infrastructure.models import PurchaseRequest

        qs = PurchaseRequest.objects.filter(organization_id=organization_id).select_related(
            "requested_by", "decided_by"
        )
        return [
            {
                "id": f"procurement:{record.id}",
                "source": "procurement",
                "source_id": str(record.id),
                "entity_type": "purchase_request",
                "entity_id": str(record.id),
                "action": "approve_purchase",
                "title": f"{record.request_no} — {record.title}",
                "description": record.description or record.vendor_name or "",
                "amount": str(record.estimated_total),
                "currency": record.currency,
                "status": _normalize_status(record.status),
                "requested_by": _user_brief(record.requested_by),
                "requested_at": _iso(record.created_at),
                "decided_by": _user_brief(record.decided_by),
                "decided_at": _iso(record.decided_at),
                "decision_notes": record.decision_notes or "",
                "metadata": {
                    "request_no": record.request_no,
                    "category": record.category,
                    "vendor_name": record.vendor_name,
                    "quantity": str(record.quantity),
                    "estimated_unit_cost": str(record.estimated_unit_cost),
                },
            }
            for record in qs[:500]
        ]

    def _ai_items(self, organization_id: UUID) -> list[dict]:
        from apps.agents.infrastructure.models import AgentTask

        qs = (
            AgentTask.objects.filter(organization_id=organization_id, requires_approval=True)
            .select_related("agent", "requested_by")
            .order_by("-created_at")
        )
        items = []
        for record in qs[:500]:
            metadata = record.metadata if isinstance(record.metadata, dict) else {}
            approval_status = str(record.approval_status or "").lower()
            if approval_status == "approved":
                status = "approved"
            elif approval_status == "rejected":
                status = "rejected"
            elif record.status == AgentTask.Status.AWAITING_APPROVAL or not approval_status:
                status = "pending"
            else:
                status = _normalize_status(record.status)
            items.append(
                {
                    "id": f"ai:{record.id}",
                    "source": "ai",
                    "source_id": str(record.id),
                    "entity_type": "agent_task",
                    "entity_id": str(record.id),
                    "action": "approve_ai_action",
                    "title": record.title,
                    "description": record.result or record.description or "",
                    "amount": metadata.get("amount"),
                    "currency": metadata.get("currency") or "USD",
                    "status": status,
                    "requested_by": _user_brief(record.requested_by),
                    "requested_at": _iso(record.created_at),
                    "decided_by": None,
                    "decided_at": _iso(record.completed_at) if approval_status else None,
                    "decision_notes": "",
                    "metadata": {
                        "task_id": str(record.id),
                        "agent": record.agent.name if record.agent else None,
                        "tool": metadata.get("tool"),
                        "record_id": metadata.get("record_id"),
                        "finance_approval_id": metadata.get("finance_approval_id"),
                        **metadata,
                    },
                }
            )
        return items

    # ── Decisions ──────────────────────────────────────────
    def decide(
        self,
        actor_id: UUID,
        organization_id: UUID,
        source: str,
        record_id: UUID,
        approve: bool,
        notes: str = "",
    ) -> dict:
        self._require_approver(actor_id, organization_id)
        if source not in _SOURCES:
            raise ValidationError("Unsupported approval source.")
        if source == "finance":
            return self._decide_finance(actor_id, organization_id, record_id, approve, notes)
        if source == "hr":
            return self._decide_hr(actor_id, organization_id, record_id, approve, notes)
        if source == "procurement":
            return self._decide_procurement(actor_id, organization_id, record_id, approve, notes)
        return self._decide_ai(actor_id, organization_id, record_id, approve, notes)

    def _check_self(self, actor_id: UUID, requested_by_id: UUID | None) -> None:
        if requested_by_id is not None and requested_by_id == actor_id:
            raise PermissionDeniedError(
                "Maker-checker: you cannot decide a request that you created."
            )

    def _find(self, actor_id: UUID, organization_id: UUID, item_id: str) -> dict:
        items = self.list_items(actor_id, organization_id)
        for item in items:
            if item["id"] == item_id:
                return item
        raise NotFoundError("Approval request not found.")

    def _decide_finance(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, approve: bool, notes: str
    ) -> dict:
        from apps.finance.infrastructure.dependencies import get_finance_service
        from apps.finance.infrastructure.models import ApprovalRequest

        record = ApprovalRequest.objects.filter(
            pk=record_id, organization_id=organization_id
        ).first()
        if record is None:
            raise NotFoundError("Approval request not found.")
        self._check_self(actor_id, record.requested_by_id)
        get_finance_service().decide_approval(actor_id, organization_id, record_id, approve, notes)
        return self._find(actor_id, organization_id, f"finance:{record_id}")

    def _decide_hr(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, approve: bool, notes: str
    ) -> dict:
        from apps.hr.infrastructure.dependencies import get_hr_service
        from apps.hr.infrastructure.models import LeaveRequest

        record = LeaveRequest.objects.filter(pk=record_id, organization_id=organization_id).first()
        if record is None:
            raise NotFoundError("Leave request not found.")
        self._check_self(actor_id, record.requested_by_id)
        get_hr_service().decide_leave(actor_id, organization_id, record_id, approve, notes)
        return self._find(actor_id, organization_id, f"hr:{record_id}")

    def _decide_procurement(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, approve: bool, notes: str
    ) -> dict:
        from apps.procurement.infrastructure.dependencies import get_procurement_service
        from apps.procurement.infrastructure.models import PurchaseRequest

        record = PurchaseRequest.objects.filter(
            pk=record_id, organization_id=organization_id
        ).first()
        if record is None:
            raise NotFoundError("Purchase request not found.")
        self._check_self(actor_id, record.requested_by_id)
        get_procurement_service().decide_request(
            actor_id,
            organization_id,
            record_id,
            "approve" if approve else "reject",
            notes,
        )
        return self._find(actor_id, organization_id, f"procurement:{record_id}")

    def _decide_ai(
        self, actor_id: UUID, organization_id: UUID, record_id: UUID, approve: bool, notes: str
    ) -> dict:
        from apps.agents.infrastructure.dependencies import get_agent_service
        from apps.agents.infrastructure.models import AgentTask

        record = AgentTask.objects.filter(pk=record_id, organization_id=organization_id).first()
        if record is None:
            raise NotFoundError("AI task not found.")
        self._check_self(actor_id, record.requested_by_id)
        get_agent_service().approve_task(actor_id, organization_id, record_id, approve, notes=notes)
        return self._find(actor_id, organization_id, f"ai:{record_id}")
