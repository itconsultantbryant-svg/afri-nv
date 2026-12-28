"""Human Resources ORM models (organization-scoped)."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel

MONEY = {"max_digits": 18, "decimal_places": 2, "default": Decimal("0.00")}


class Employee(BaseModel):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full time"
        PART_TIME = "part_time", "Part time"
        CONTRACT = "contract", "Contract"
        INTERN = "intern", "Intern"
        VOLUNTEER = "volunteer", "Volunteer"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PROBATION = "probation", "Probation"
        ON_LEAVE = "on_leave", "On leave"
        SUSPENDED = "suspended", "Suspended"
        TERMINATED = "terminated", "Terminated"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="hr_employees"
    )
    employee_no = models.CharField(max_length=64)
    first_name = models.CharField(max_length=128)
    last_name = models.CharField(max_length=128, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    department = models.CharField(max_length=128, blank=True, default="", db_index=True)
    position = models.CharField(max_length=128, blank=True, default="")
    employment_type = models.CharField(
        max_length=24, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME
    )
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    hire_date = models.DateField(null=True, blank=True)
    contract_end_date = models.DateField(null=True, blank=True)
    salary = models.DecimalField(null=True, blank=True, **MONEY)
    currency = models.CharField(max_length=8, default="USD")
    emergency_contact = models.CharField(max_length=255, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "hr_employee"
        ordering = ("last_name", "first_name")
        unique_together = ("organization", "employee_no")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "department"]),
        ]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.employee_no

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class LeaveRequest(BaseModel):
    class Type(models.TextChoices):
        ANNUAL = "annual", "Annual leave"
        SICK = "sick", "Sick leave"
        UNPAID = "unpaid", "Unpaid leave"
        MATERNITY = "maternity", "Maternity leave"
        PATERNITY = "paternity", "Paternity leave"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.CASCADE, related_name="hr_leave_requests"
    )
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.CharField(max_length=24, choices=Type.choices, default=Type.ANNUAL)
    start_date = models.DateField()
    end_date = models.DateField()
    days = models.DecimalField(max_digits=6, decimal_places=1, default=Decimal("1.0"))
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="hr_leave_requests",
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_leave_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "hr_leave_request"
        ordering = ("-start_date", "-created_at")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.employee_id} {self.leave_type} {self.start_date}"
