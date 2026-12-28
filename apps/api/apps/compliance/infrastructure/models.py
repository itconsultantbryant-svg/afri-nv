"""Compliance, risk, and governance ORM models (organization-scoped)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel


class ComplianceRecord(BaseModel):
    class Category(models.TextChoices):
        POLICY = "policy", "Policy"
        LICENSE = "license", "License / permit"
        CONTRACT = "contract", "Contract"
        RISK = "risk", "Risk register item"
        AUDIT = "audit", "Audit / control"
        INCIDENT = "incident", "Incident"
        TRAINING = "training", "Training"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLIANT = "compliant", "Compliant"
        NON_COMPLIANT = "non_compliant", "Non-compliant"
        EXPIRED = "expired", "Expired"
        CLOSED = "closed", "Closed"

    class RiskLevel(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="compliance_records",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    category = models.CharField(
        max_length=16, choices=Category.choices, default=Category.POLICY, db_index=True
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True
    )
    risk_level = models.CharField(
        max_length=16, choices=RiskLevel.choices, default=RiskLevel.MEDIUM
    )
    owner_name = models.CharField(max_length=128, blank=True, default="")
    reference = models.CharField(max_length=128, blank=True, default="")
    due_date = models.DateField(null=True, blank=True, db_index=True)
    review_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    evidence_notes = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_compliance_records",
    )

    class Meta:
        db_table = "compliance_record"
        ordering = ("due_date", "-created_at")
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "category"]),
        ]

    def __str__(self) -> str:
        return self.title
