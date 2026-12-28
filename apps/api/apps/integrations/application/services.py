"""Integration marketplace application service."""

from __future__ import annotations

import json
from uuid import UUID

from django.utils import timezone

from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.integrations.domain.catalog import INTEGRATION_BY_PROVIDER, INTEGRATION_CATALOG
from apps.integrations.infrastructure.models import IntegrationConnection, IntegrationEvent
from apps.organizations.domain.repositories import AbstractMembershipRepository
from infrastructure.security.crypto import decrypt_value, encrypt_value


class IntegrationsService:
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

    def _require_admin(self, user_id: UUID, organization_id: UUID) -> str:
        role = self._role(user_id, organization_id)
        if role not in {"owner", "admin"}:
            raise PermissionDeniedError("Only owners and admins can manage integrations.")
        return role

    def _definition(self, provider: str) -> dict:
        definition = INTEGRATION_BY_PROVIDER.get(provider)
        if definition is None:
            raise ValidationError("Unknown integration provider.")
        return definition

    def _event(
        self,
        organization_id: UUID,
        provider: str,
        event_type: str,
        message: str,
        actor_id: UUID | None = None,
        connection: IntegrationConnection | None = None,
        metadata: dict | None = None,
    ) -> IntegrationEvent:
        return IntegrationEvent.objects.create(
            organization_id=organization_id,
            connection=connection,
            provider=provider,
            event_type=event_type,
            message=message[:500],
            actor_id=actor_id,
            metadata=metadata or {},
        )

    def catalog(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        connections = {
            conn.provider: conn
            for conn in IntegrationConnection.objects.filter(organization_id=organization_id)
        }
        items = []
        for definition in INTEGRATION_CATALOG:
            conn = connections.get(definition["provider"])
            item = dict(definition)
            item["connected"] = bool(conn and conn.status == IntegrationConnection.Status.ACTIVE)
            item["connection"] = self._connection_payload(conn) if conn else None
            items.append(item)
        return {
            "categories": sorted({item["category"] for item in INTEGRATION_CATALOG}),
            "integrations": items,
            "connected_count": sum(1 for item in items if item["connected"]),
        }

    def _connection_payload(self, conn: IntegrationConnection | None) -> dict | None:
        if conn is None:
            return None
        return {
            "id": str(conn.id),
            "provider": conn.provider,
            "display_name": conn.display_name,
            "category": conn.category,
            "status": conn.status,
            "auth_type": conn.auth_type,
            "config": conn.config or {},
            "has_credentials": bool(conn.credentials_encrypted),
            "scopes": conn.scopes or [],
            "is_active": conn.is_active,
            "connected_at": conn.connected_at.isoformat() if conn.connected_at else None,
            "last_checked_at": (conn.last_checked_at.isoformat() if conn.last_checked_at else None),
            "last_error": conn.last_error,
        }

    def list_connections(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        connections = IntegrationConnection.objects.filter(organization_id=organization_id)
        return [self._connection_payload(conn) for conn in connections]

    def connect(self, actor_id: UUID, organization_id: UUID, provider: str, data: dict) -> dict:
        self._require_admin(actor_id, organization_id)
        definition = self._definition(provider)
        config = dict(data.get("config") or {})
        credentials = dict(data.get("credentials") or {})
        mode = definition.get("mode")
        if mode == "credentials":
            missing = [
                field
                for field in definition.get("required_fields", [])
                if not str(config.get(field, "")).strip()
            ]
            secret_fields = definition.get("secret_fields", [])
            missing_secrets = [
                field for field in secret_fields if not str(credentials.get(field, "")).strip()
            ]
            if missing or missing_secrets:
                raise ValidationError(
                    "Missing required configuration: " + ", ".join(missing + missing_secrets)
                )
        elif mode == "oauth":
            missing = [
                field
                for field in definition.get("required_fields", [])
                if not str(config.get(field, "")).strip()
            ]
            if missing:
                raise ValidationError("Missing required configuration: " + ", ".join(missing))
        # Native integrations are authorized through their dedicated OAuth
        # screens; saving a connection here records workspace enablement.
        encrypted = encrypt_value(json.dumps(credentials)) if credentials else ""
        conn, created = IntegrationConnection.objects.update_or_create(
            organization_id=organization_id,
            provider=provider,
            defaults={
                "display_name": definition["name"],
                "category": definition["category"],
                "status": IntegrationConnection.Status.ACTIVE,
                "auth_type": mode or "credentials",
                "config": config,
                "credentials_encrypted": encrypted,
                "scopes": definition.get("scopes", []),
                "connected_by_id": actor_id,
                "connected_at": timezone.now(),
                "last_checked_at": timezone.now(),
                "last_error": "",
                "is_active": True,
            },
        )
        self._event(
            organization_id,
            provider,
            "connect",
            f"{definition['name']} connection {'created' if created else 'updated'}.",
            actor_id,
            conn,
            {"mode": mode, "required_permissions": definition.get("scopes", [])},
        )
        return self._connection_payload(conn)

    def test_connection(self, actor_id: UUID, organization_id: UUID, provider: str) -> dict:
        self._require_member(actor_id, organization_id)
        definition = self._definition(provider)
        conn = IntegrationConnection.objects.filter(
            organization_id=organization_id, provider=provider
        ).first()
        if conn is None:
            raise NotFoundError("Connection not found.")
        errors: list[str] = []
        if definition.get("mode") == "credentials":
            for field in definition.get("required_fields", []):
                if not str((conn.config or {}).get(field, "")).strip():
                    errors.append(f"Missing {field}")
            if definition.get("secret_fields") and not conn.credentials_encrypted:
                errors.append("Missing stored credentials")
            elif conn.credentials_encrypted:
                try:
                    secrets = json.loads(decrypt_value(conn.credentials_encrypted))
                    for field in definition.get("secret_fields", []):
                        if not str(secrets.get(field, "")).strip():
                            errors.append(f"Missing {field}")
                except Exception:
                    errors.append("Stored credentials could not be decrypted")
        conn.last_checked_at = timezone.now()
        if errors:
            conn.status = IntegrationConnection.Status.ERROR
            conn.last_error = "; ".join(errors)[:500]
        else:
            conn.status = IntegrationConnection.Status.ACTIVE
            conn.last_error = ""
        conn.save(update_fields=["status", "last_error", "last_checked_at", "updated_at"])
        self._event(
            organization_id,
            provider,
            "test",
            "Connection check passed."
            if not errors
            else f"Connection check failed: {conn.last_error}",
            actor_id,
            conn,
            {"ok": not errors, "errors": errors},
        )
        return {"ok": not errors, "errors": errors, "connection": self._connection_payload(conn)}

    def disconnect(self, actor_id: UUID, organization_id: UUID, provider: str) -> dict:
        self._require_admin(actor_id, organization_id)
        definition = self._definition(provider)
        conn = IntegrationConnection.objects.filter(
            organization_id=organization_id, provider=provider
        ).first()
        if conn is None:
            raise NotFoundError("Connection not found.")
        conn.status = IntegrationConnection.Status.DISCONNECTED
        conn.is_active = False
        conn.credentials_encrypted = ""
        conn.save(
            update_fields=[
                "status",
                "is_active",
                "credentials_encrypted",
                "updated_at",
            ]
        )
        self._event(
            organization_id,
            provider,
            "disconnect",
            f"{definition['name']} disconnected and stored credentials revoked.",
            actor_id,
            conn,
        )
        return self._connection_payload(conn)

    def events(
        self, actor_id: UUID, organization_id: UUID, provider: str | None = None
    ) -> list[IntegrationEvent]:
        self._require_member(actor_id, organization_id)
        qs = IntegrationEvent.objects.filter(organization_id=organization_id)
        if provider:
            qs = qs.filter(provider=provider)
        return list(qs[:200])
