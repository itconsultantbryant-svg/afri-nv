"""Internal communications ORM models (organization-scoped).

Channels (announcements / general / department), direct messages between
members, and per-user read receipts. Notifications are delivered through
the existing dashboard Notification model.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from infrastructure.persistence.base import BaseModel


class Channel(BaseModel):
    class Kind(models.TextChoices):
        ANNOUNCEMENT = "announcement", "Announcements"
        GENERAL = "general", "General"
        DEPARTMENT = "department", "Department"

    class Provider(models.TextChoices):
        NONE = "none", "None"
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="comm_channels",
    )
    name = models.CharField(max_length=128)
    kind = models.CharField(
        max_length=16, choices=Kind.choices, default=Kind.GENERAL, db_index=True
    )
    description = models.TextField(blank=True, default="")
    department = models.CharField(max_length=128, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comm_channels",
    )
    provider = models.CharField(
        max_length=16, choices=Provider.choices, default=Provider.NONE, db_index=True
    )
    external_address = models.CharField(max_length=255, blank=True, default="")
    inbound_secret = models.CharField(max_length=255, blank=True, default="")
    provider_config = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "communications_channel"
        ordering = ("name",)
        unique_together = ("organization", "name")
        indexes = [models.Index(fields=["organization", "kind"])]

    def __str__(self) -> str:
        return f"#{self.name}"


class Message(BaseModel):
    """Exactly one of ``channel`` / ``recipient`` is set."""

    class Source(models.TextChoices):
        INTERNAL = "internal", "Internal"
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"
        WEBHOOK = "webhook", "Webhook"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="comm_messages",
    )
    channel = models.ForeignKey(
        Channel,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="sent_comm_messages",
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="received_comm_messages",
    )
    body = models.TextField()
    attachments = models.JSONField(default=list, blank=True)
    source = models.CharField(
        max_length=16, choices=Source.choices, default=Source.INTERNAL, db_index=True
    )
    external_sender = models.CharField(max_length=255, blank=True, default="")
    external_id = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "communications_message"
        ordering = ("created_at",)
        indexes = [
            models.Index(fields=["organization", "channel", "created_at"]),
            models.Index(fields=["organization", "recipient", "created_at"]),
            models.Index(fields=["organization", "sender", "created_at"]),
        ]

    def __str__(self) -> str:
        return self.body[:60]


class MessageRead(BaseModel):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="reads")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comm_reads",
    )
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "communications_message_read"
        unique_together = ("message", "user")
        indexes = [models.Index(fields=["user", "read_at"])]
