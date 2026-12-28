"""Human Resources application service."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from django.db.models import Q
from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.hr.infrastructure.models import Employee, LeaveRequest
from apps.organizations.domain.repositories import AbstractMembershipRepository

_APPROVER_ROLES = frozenset({"owner", "admin", "approver"})
_WRITER_ROLES = frozenset({"owner", "admin", "member"})


class HrService:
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
            raise PermissionDeniedError("Your role cannot modify HR records.")
        return role

    def _require_approver(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in _APPROVER_ROLES:
            raise PermissionDeniedError("Only owners, admins, or approvers can decide leave.")
        return role

    # ── Employees ────────────────────────────────────────────
    def list_employees(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[Employee]:
        self._require_member(actor_id, organization_id)
        qs = Employee.objects.filter(organization_id=organization_id)
        filters = filters or {}
        if filters.get("department"):
            qs = qs.filter(department__iexact=filters["department"])
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("search"):
            q = filters["search"]
            qs = qs.filter(
                Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
            )
        return list(qs[:500])

    def get_employee(self, actor_id: UUID, organization_id: UUID, employee_id: UUID) -> Employee:
        self._require_member(actor_id, organization_id)
        employee = Employee.objects.filter(pk=employee_id, organization_id=organization_id).first()
        if employee is None:
            raise NotFoundError("Employee not found.")
        return employee

    def create_employee(self, actor_id: UUID, organization_id: UUID, data: dict) -> Employee:
        self._require_writer(actor_id, organization_id)
        if not str(data.get("first_name", "")).strip():
            raise ValidationError("First name is required.")
        employee_no = str(data.get("employee_no", "")).strip()
        if not employee_no:
            count = Employee.objects.filter(organization_id=organization_id).count()
            employee_no = f"EMP-{count + 1:04d}"
        allowed = {
            "first_name",
            "last_name",
            "email",
            "phone",
            "department",
            "position",
            "employment_type",
            "status",
            "hire_date",
            "contract_end_date",
            "salary",
            "currency",
            "emergency_contact",
            "notes",
            "metadata",
        }
        payload = {key: data[key] for key in allowed if key in data and data[key] is not None}
        return Employee.objects.create(
            organization_id=organization_id, employee_no=employee_no, **payload
        )

    def update_employee(
        self, actor_id: UUID, organization_id: UUID, employee_id: UUID, data: dict
    ) -> Employee:
        self._require_writer(actor_id, organization_id)
        employee = self.get_employee(actor_id, organization_id, employee_id)
        allowed = {
            "employee_no",
            "first_name",
            "last_name",
            "email",
            "phone",
            "department",
            "position",
            "employment_type",
            "status",
            "hire_date",
            "contract_end_date",
            "salary",
            "currency",
            "emergency_contact",
            "notes",
            "metadata",
        }
        for key in allowed:
            if key in data:
                setattr(employee, key, data[key])
        employee.save()
        return employee

    def delete_employee(self, actor_id: UUID, organization_id: UUID, employee_id: UUID) -> None:
        self._require_writer(actor_id, organization_id)
        employee = self.get_employee(actor_id, organization_id, employee_id)
        if employee.leave_requests.filter(status=LeaveRequest.Status.PENDING).exists():
            raise ValidationError("Resolve pending leave requests before deleting this employee.")
        employee.delete()

    # ── Leave ────────────────────────────────────────────────
    def list_leave(
        self, actor_id: UUID, organization_id: UUID, filters: dict | None = None
    ) -> list[LeaveRequest]:
        self._require_member(actor_id, organization_id)
        qs = LeaveRequest.objects.filter(organization_id=organization_id).select_related("employee")
        filters = filters or {}
        if filters.get("status"):
            qs = qs.filter(status=filters["status"])
        if filters.get("employee_id"):
            qs = qs.filter(employee_id=filters["employee_id"])
        return list(qs[:300])

    def create_leave(self, actor_id: UUID, organization_id: UUID, data: dict) -> LeaveRequest:
        self._require_writer(actor_id, organization_id)
        employee = Employee.objects.filter(
            pk=data.get("employee_id"), organization_id=organization_id
        ).first()
        if employee is None:
            raise ValidationError("Select a valid employee.")
        start: date = data["start_date"]
        end: date = data["end_date"]
        if end < start:
            raise ValidationError("Leave end date cannot be before start date.")
        days = Decimal(str(data.get("days") or ((end - start).days + 1)))
        if days <= 0:
            raise ValidationError("Leave days must be greater than zero.")
        return LeaveRequest.objects.create(
            organization_id=organization_id,
            employee=employee,
            leave_type=data.get("leave_type", LeaveRequest.Type.ANNUAL),
            start_date=start,
            end_date=end,
            days=days,
            reason=data.get("reason", ""),
            requested_by_id=actor_id,
        )

    def decide_leave(
        self,
        actor_id: UUID,
        organization_id: UUID,
        leave_id: UUID,
        approve: bool,
        notes: str = "",
    ) -> LeaveRequest:
        self._require_approver(actor_id, organization_id)
        leave = LeaveRequest.objects.filter(pk=leave_id, organization_id=organization_id).first()
        if leave is None:
            raise NotFoundError("Leave request not found.")
        if leave.status != LeaveRequest.Status.PENDING:
            raise ValidationError("This leave request has already been decided.")
        leave.status = LeaveRequest.Status.APPROVED if approve else LeaveRequest.Status.REJECTED
        leave.decided_by_id = actor_id
        leave.decided_at = timezone.now()
        leave.decision_notes = notes
        leave.save()
        if approve and leave.employee.status == Employee.Status.ACTIVE:
            leave.employee.status = Employee.Status.ON_LEAVE
            leave.employee.save(update_fields=["status", "updated_at"])
        return leave

    def summary(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        employees = Employee.objects.filter(organization_id=organization_id)
        leave = LeaveRequest.objects.filter(organization_id=organization_id)
        today = timezone.localdate()
        return {
            "employees": employees.count(),
            "active_employees": employees.filter(status=Employee.Status.ACTIVE).count(),
            "departments": list(
                employees.exclude(department="")
                .values_list("department", flat=True)
                .distinct()
                .order_by("department")
            ),
            "pending_leave": leave.filter(status=LeaveRequest.Status.PENDING).count(),
            "approved_leave": leave.filter(status=LeaveRequest.Status.APPROVED).count(),
            "contracts_expiring_60d": employees.filter(
                contract_end_date__gte=today, contract_end_date__lte=today + timedelta(days=60)
            ).count(),
        }
