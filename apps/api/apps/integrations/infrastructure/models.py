"""Integration marketplace ORM models (organization-scoped)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel


class IntegrationConnection(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        DISCONNECTED = "disconnected", "Disconnected"
        ERROR = "error", "Error"
        PENDING = "pending", "Pending"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="integration_connections",
    )
    provider = models.CharField(max_length=64, db_index=True)
    display_name = models.CharField(max_length=128, blank=True, default="")
    category = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    auth_type = models.CharField(max_length=32, blank=True, default="credentials")
    config = models.JSONField(default=dict, blank=True)
    credentials_encrypted = models.TextField(blank=True, default="")
    scopes = models.JSONField(default=list, blank=True)
    connected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="integration_connections",
    )
    connected_at = models.DateTimeField(null=True, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=500, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "integrations_connection"
        ordering = ("provider",)
        unique_together = ("organization", "provider")
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self) -> str:
        return f"{self.organization_id}:{self.provider}"


class IntegrationEvent(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="integration_events",
    )
    connection = models.ForeignKey(
        IntegrationConnection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
    )
    provider = models.CharField(max_length=64, db_index=True)
    event_type = models.CharField(max_length=32)
    message = models.CharField(max_length=500, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="integration_events",
    )

    class Meta:
        db_table = "integrations_event"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["organization", "provider"])]

    def __str__(self) -> str:
        return f"{self.provider}:{self.event_type}"
