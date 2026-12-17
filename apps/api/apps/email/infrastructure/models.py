"""Gmail connection storage."""

from __future__ import annotations

from django.db import models

from infrastructure.persistence.base import BaseModel


class GmailConnection(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="gmail_connections",
    )
    user = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="gmail_connections"
    )
    email = models.EmailField(blank=True, default="")
    # Fernet-encrypted OAuth tokens.
    access_token = models.TextField(blank=True, default="")
    refresh_token = models.TextField(blank=True, default="")
    expires_at = models.DateTimeField(null=True, blank=True)
    scopes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "email_gmail_connection"
        unique_together = ("organization", "user")
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["organization"])]

    def __str__(self) -> str:
        return f"{self.email or self.user_id} @ {self.organization_id}"
