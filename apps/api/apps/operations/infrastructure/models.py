"""Business Operations ORM models (organization-scoped)."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel

MONEY = {"max_digits": 18, "decimal_places": 2, "default": Decimal("0.00")}


class Department(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="departments",
    )
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=64, blank=True, default="")
    description = models.TextField(blank=True, default="")
    manager_name = models.CharField(max_length=255, blank=True, default="")
    cost_center = models.CharField(max_length=128, blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_departments",
    )

    class Meta:
        db_table = "operations_department"
        ordering = ("name",)
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "name"]),
        ]

    def __str__(self) -> str:
        return self.name


class Asset(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        IN_MAINTENANCE = "in_maintenance", "In maintenance"
        RETIRED = "retired", "Retired"
        LOST = "lost", "Lost"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="operations_assets",
    )
    name = models.CharField(max_length=255)
    asset_tag = models.CharField(max_length=64)
    category = models.CharField(max_length=64, blank=True, default="equipment")
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    description = models.TextField(blank=True, default="")
    location = models.CharField(max_length=255, blank=True, default="")
    assigned_to_name = models.CharField(max_length=255, blank=True, default="")
    serial_number = models.CharField(max_length=128, blank=True, default="")
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(**MONEY)
    current_value = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    warranty_until = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_assets",
    )

    class Meta:
        db_table = "operations_asset"
        ordering = ("name",)
        unique_together = ("organization", "asset_tag")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.asset_tag} — {self.name}"


class SoftwareLicense(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        EXPIRING = "expiring", "Expiring soon"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    class BillingCycle(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        ANNUAL = "annual", "Annual"
        ONE_TIME = "one_time", "One-time"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="software_licenses",
    )
    name = models.CharField(max_length=255)
    vendor = models.CharField(max_length=255, blank=True, default="")
    license_key = models.CharField(max_length=255, blank=True, default="")
    seats_total = models.PositiveIntegerField(default=0)
    seats_used = models.PositiveIntegerField(default=0)
    cost = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    billing_cycle = models.CharField(
        max_length=16, choices=BillingCycle.choices, default=BillingCycle.MONTHLY
    )
    renewal_date = models.DateField(null=True, blank=True, db_index=True)
    owner_name = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_software_licenses",
    )

    class Meta:
        db_table = "operations_software_license"
        ordering = ("renewal_date", "name")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "renewal_date"]),
        ]

    def __str__(self) -> str:
        return self.name


class Contract(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        RENEWAL_DUE = "renewal_due", "Renewal due"
        EXPIRED = "expired", "Expired"
        TERMINATED = "terminated", "Terminated"

    class ContractType(models.TextChoices):
        VENDOR = "vendor", "Vendor"
        CUSTOMER = "customer", "Customer"
        EMPLOYMENT = "employment", "Employment"
        LEASE = "lease", "Lease"
        PARTNERSHIP = "partnership", "Partnership"
        OTHER = "other", "Other"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="business_contracts",
    )
    title = models.CharField(max_length=255)
    counterparty = models.CharField(max_length=255)
    contract_type = models.CharField(
        max_length=24, choices=ContractType.choices, default=ContractType.VENDOR
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True, db_index=True)
    renewal_date = models.DateField(null=True, blank=True)
    value_amount = models.DecimalField(**MONEY)
    currency = models.CharField(max_length=8, default="USD")
    owner_name = models.CharField(max_length=255, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_business_contracts",
    )

    class Meta:
        db_table = "operations_contract"
        ordering = ("end_date", "title")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "end_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} — {self.counterparty}"


class BusinessObjective(BaseModel):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        ON_TRACK = "on_track", "On track"
        AT_RISK = "at_risk", "At risk"
        BEHIND = "behind", "Behind"
        ACHIEVED = "achieved", "Achieved"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="business_objectives",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    department = models.CharField(max_length=255, blank=True, default="")
    owner_name = models.CharField(max_length=255, blank=True, default="")
    period = models.CharField(max_length=64, blank=True, default="")
    metric_name = models.CharField(max_length=255, blank=True, default="")
    target_value = models.DecimalField(**MONEY)
    current_value = models.DecimalField(**MONEY)
    unit = models.CharField(max_length=32, blank=True, default="")
    progress = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.NOT_STARTED, db_index=True
    )
    due_date = models.DateField(null=True, blank=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_business_objectives",
    )

    class Meta:
        db_table = "operations_business_objective"
        ordering = ("due_date", "-created_at")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "department"]),
        ]

    def __str__(self) -> str:
        return self.title
