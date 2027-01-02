"""Communication & collaboration application service.

Channels (announcements/general/department), direct messages between
organization members, and read receipts. Delivery notifications reuse the
dashboard Notification model; unread state is tracked per message.
"""

from __future__ import annotations

from uuid import UUID

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.communications.infrastructure.models import Channel, Message, MessageRead
from apps.core.domain.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from apps.organizations.domain.repositories import AbstractMembershipRepository
from apps.organizations.infrastructure.models import Membership

_ANNOUNCER_ROLES = frozenset({"owner", "admin"})
_WRITER_ROLES = frozenset({"owner", "admin", "member", "accountant", "approver"})
_DEFAULT_CHANNELS = (
    (Channel.Kind.ANNOUNCEMENT, "announcements", "Official organization announcements"),
    (Channel.Kind.GENERAL, "general", "Everyday discussion for the whole organization"),
)


def _display_name(user) -> str:
    if user is None:
        return "External"
    name = (user.get_full_name() or "").strip()
    return name or user.email or "Member"


class CommunicationsService:
    def __init__(self, membership_repository: AbstractMembershipRepository) -> None:
        self._memberships = membership_repository

    # ── guards ──────────────────────────────────────────────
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
            raise PermissionDeniedError("Your role cannot post messages.")
        return role

    # ── channels ────────────────────────────────────────────
    def ensure_default_channels(self, actor_id: UUID, organization_id: UUID) -> list[Channel]:
        self._require_member(actor_id, organization_id)
        for kind, name, description in _DEFAULT_CHANNELS:
            Channel.objects.get_or_create(
                organization_id=organization_id,
                name=name,
                defaults={"kind": kind, "description": description, "created_by_id": actor_id},
            )
        return list(
            Channel.objects.filter(organization_id=organization_id).order_by("kind", "name")
        )

    def create_channel(self, actor_id: UUID, organization_id: UUID, data: dict) -> Channel:
        role = self._require_writer(actor_id, organization_id)
        name = str(data.get("name", "")).strip().lower().lstrip("#")[:128]
        if not name:
            raise ValidationError("Channel name is required.")
        kind = str(data.get("kind") or Channel.Kind.GENERAL)
        if kind not in Channel.Kind.values:
            raise ValidationError("Channel kind must be announcement, general, or department.")
        if kind == Channel.Kind.ANNOUNCEMENT and role not in _ANNOUNCER_ROLES:
            raise PermissionDeniedError("Only owners and admins can create announcement channels.")
        if Channel.objects.filter(organization_id=organization_id, name=name).exists():
            raise ValidationError("A channel with this name already exists.")
        provider = str(data.get("provider") or Channel.Provider.NONE)
        if provider not in Channel.Provider.values:
            raise ValidationError("Provider must be none, email, or sms.")
        if provider != Channel.Provider.NONE and role not in _ANNOUNCER_ROLES:
            raise PermissionDeniedError(
                "Only owners and admins can configure external channel ingestion."
            )
        return Channel.objects.create(
            organization_id=organization_id,
            name=name,
            kind=kind,
            description=str(data.get("description", "") or "")[:1000],
            department=str(data.get("department", "") or "")[:128],
            created_by_id=actor_id,
            provider=provider,
            external_address=str(data.get("external_address", "") or "")[:255],
            inbound_secret=str(data.get("inbound_secret", "") or "")[:255],
            provider_config=data.get("provider_config") or {},
        )

    def list_channels(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self.ensure_default_channels(actor_id, organization_id)
        channels = Channel.objects.filter(organization_id=organization_id).order_by("kind", "name")
        result = []
        for channel in channels:
            last = channel.messages.order_by("-created_at").first()
            unread = (
                Message.objects.filter(channel=channel)
                .exclude(sender_id=actor_id)
                .exclude(reads__user_id=actor_id)
                .count()
            )
            result.append(
                {
                    "channel": channel,
                    "unread_count": unread,
                    "last_message": (
                        {
                            "body": last.body[:160],
                            "sender_name": _display_name(last.sender),
                            "created_at": last.created_at,
                        }
                        if last
                        else None
                    ),
                }
            )
        return result

    def configure_channel(
        self, actor_id: UUID, organization_id: UUID, channel_id: UUID, data: dict
    ) -> Channel:
        role = self._require_writer(actor_id, organization_id)
        if role not in _ANNOUNCER_ROLES:
            raise PermissionDeniedError("Only owners and admins can configure channel ingestion.")
        channel = self._get_channel(organization_id, channel_id)
        if "provider" in data:
            provider = str(data.get("provider") or Channel.Provider.NONE)
            if provider not in Channel.Provider.values:
                raise ValidationError("Provider must be none, email, or sms.")
            channel.provider = provider
        if "external_address" in data:
            channel.external_address = str(data.get("external_address") or "")[:255]
        if "inbound_secret" in data:
            channel.inbound_secret = str(data.get("inbound_secret") or "")[:255]
        if "provider_config" in data and isinstance(data.get("provider_config"), dict):
            channel.provider_config = data.get("provider_config") or {}
        if channel.provider != Channel.Provider.NONE and not channel.inbound_secret:
            raise ValidationError(
                "An inbound secret is required when enabling email/SMS ingestion."
            )
        channel.save(
            update_fields=[
                "provider",
                "external_address",
                "inbound_secret",
                "provider_config",
                "updated_at",
            ]
        )
        return channel

    def ingest_inbound(
        self,
        *,
        channel_id: UUID,
        secret: str,
        sender: str,
        body: str,
        source: str,
        external_id: str = "",
        attachments: list | None = None,
    ) -> Message:
        import hmac

        channel = Channel.objects.filter(pk=channel_id).select_related("organization").first()
        if channel is None:
            raise NotFoundError("Channel not found.")
        if channel.provider == Channel.Provider.NONE or not channel.inbound_secret:
            raise ValidationError("Email/SMS ingestion is not configured for this channel.")
        if not secret or not hmac.compare_digest(str(secret), channel.inbound_secret):
            raise PermissionDeniedError("Invalid ingestion secret.")
        normalized_source = str(source or "").lower()
        if normalized_source not in {Channel.Provider.EMAIL, Channel.Provider.SMS, "webhook"}:
            raise ValidationError("source must be email, sms, or webhook.")
        text = str(body or "").strip()
        if not text:
            raise ValidationError("Message body is required.")
        msg = Message.objects.create(
            organization_id=channel.organization_id,
            channel=channel,
            sender=None,
            body=text[:10000],
            attachments=attachments or [],
            source=normalized_source,
            external_sender=str(sender or "")[:255],
            external_id=str(external_id or "")[:255],
        )
        # Notify org admins/owners that an external message arrived (real DB notification).
        from apps.dashboard.infrastructure.models import Notification
        from apps.organizations.infrastructure.models import Membership

        memberships = Membership.objects.filter(
            organization_id=channel.organization_id, role__in=["owner", "admin"]
        ).select_related("user")
        Notification.objects.bulk_create(
            [
                Notification(
                    user=m.user,
                    organization_id=channel.organization_id,
                    type="info",
                    title=f"New {normalized_source} message in #{channel.name}",
                    body=f"{(sender or 'External')[:80]}: {text[:140]}",
                    link="/communications",
                )
                for m in memberships
            ]
        )
        return msg

    def _get_channel(self, organization_id: UUID, channel_id: UUID) -> Channel:
        channel = Channel.objects.filter(pk=channel_id, organization_id=organization_id).first()
        if channel is None:
            raise NotFoundError("Channel not found.")
        return channel

    # ── messages ────────────────────────────────────────────
    def _notify(self, rows: list[dict]) -> None:
        if not rows:
            return
        from apps.dashboard.infrastructure.models import Notification

        Notification.objects.bulk_create([Notification(**row) for row in rows])

    @transaction.atomic
    def send_message(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        body: str,
        channel_id: UUID | None = None,
        recipient_id: UUID | None = None,
        attachments: list | None = None,
    ) -> Message:
        role = self._require_writer(actor_id, organization_id)
        text = (body or "").strip()
        if not text:
            raise ValidationError("Message body is required.")
        if len(text) > 10000:
            raise ValidationError("Message is too long (max 10000 characters).")
        if bool(channel_id) == bool(recipient_id):
            raise ValidationError("Choose exactly one target: a channel or a direct recipient.")

        channel = None
        recipient = None
        if channel_id:
            channel = self._get_channel(organization_id, channel_id)
            if channel.kind == Channel.Kind.ANNOUNCEMENT and role not in _ANNOUNCER_ROLES:
                raise PermissionDeniedError(
                    "Only owners and admins can post in the announcements channel."
                )
        else:
            if str(recipient_id) == str(actor_id):
                raise ValidationError("You cannot send a direct message to yourself.")
            membership = self._memberships.get(recipient_id, organization_id)
            if membership is None:
                raise ValidationError("Recipient is not a member of this organization.")
            from apps.accounts.infrastructure.models import User

            recipient = User.objects.filter(pk=recipient_id).first()
            if recipient is None:
                raise ValidationError("Recipient is not a member of this organization.")

        message = Message.objects.create(
            organization_id=organization_id,
            channel=channel,
            sender_id=actor_id,
            recipient=recipient,
            body=text,
            attachments=list(attachments or [])[:10],
        )

        from apps.accounts.infrastructure.models import User

        sender = User.objects.filter(pk=actor_id).first()
        sender_name = _display_name(sender)
        snippet = text[:160]
        if recipient is not None:
            self._notify(
                [
                    {
                        "user_id": recipient.id,
                        "organization_id": organization_id,
                        "title": f"New direct message from {sender_name}",
                        "body": snippet,
                        "type": "info",
                        "link": "/communications",
                    }
                ]
            )
        elif channel is not None and channel.kind == Channel.Kind.ANNOUNCEMENT:
            member_ids = list(
                Membership.objects.filter(organization_id=organization_id, user_id__is_active=True)
                .exclude(user_id=actor_id)
                .values_list("user_id", flat=True)
            )
            self._notify(
                [
                    {
                        "user_id": user_id,
                        "organization_id": organization_id,
                        "title": f"Announcement in #{channel.name}",
                        "body": snippet,
                        "type": "info",
                        "link": "/communications",
                    }
                    for user_id in member_ids
                ]
            )
        return message

    def list_channel_messages(
        self, actor_id: UUID, organization_id: UUID, channel_id: UUID
    ) -> list[Message]:
        self._require_member(actor_id, organization_id)
        self._get_channel(organization_id, channel_id)
        return list(
            Message.objects.filter(organization_id=organization_id, channel_id=channel_id)
            .select_related("sender")
            .order_by("created_at")[:300]
        )

    def list_dm_messages(
        self, actor_id: UUID, organization_id: UUID, other_user_id: UUID
    ) -> list[Message]:
        self._require_member(actor_id, organization_id)
        if self._memberships.get(other_user_id, organization_id) is None:
            raise NotFoundError("User not found in this organization.")
        thread = Q(sender_id=actor_id, recipient_id=other_user_id) | Q(
            sender_id=other_user_id, recipient_id=actor_id
        )
        return list(
            Message.objects.filter(organization_id=organization_id)
            .filter(thread)
            .select_related("sender", "recipient")
            .order_by("created_at")[:300]
        )

    def list_contacts(self, actor_id: UUID, organization_id: UUID) -> list[dict]:
        self._require_member(actor_id, organization_id)
        memberships = (
            Membership.objects.filter(organization_id=organization_id, user__is_active=True)
            .exclude(user_id=actor_id)
            .select_related("user")
        )
        contacts = []
        for membership in memberships:
            other_id = membership.user_id
            last = (
                Message.objects.filter(organization_id=organization_id)
                .filter(
                    Q(sender_id=actor_id, recipient_id=other_id)
                    | Q(sender_id=other_id, recipient_id=actor_id)
                )
                .order_by("-created_at")
                .first()
            )
            unread = (
                Message.objects.filter(
                    organization_id=organization_id, sender_id=other_id, recipient_id=actor_id
                )
                .exclude(reads__user_id=actor_id)
                .count()
            )
            contacts.append(
                {
                    "user_id": other_id,
                    "name": _display_name(membership.user),
                    "email": membership.user.email,
                    "role": membership.role,
                    "unread_count": unread,
                    "last_message_at": last.created_at if last else None,
                    "last_message": last.body[:160] if last else "",
                }
            )
        contacts.sort(
            key=lambda c: (c["last_message_at"] is not None, c["last_message_at"]),
            reverse=True,
        )
        return contacts

    @transaction.atomic
    def mark_read(
        self,
        actor_id: UUID,
        organization_id: UUID,
        *,
        channel_id: UUID | None = None,
        user_id: UUID | None = None,
    ) -> int:
        self._require_member(actor_id, organization_id)
        if bool(channel_id) == bool(user_id):
            raise ValidationError("Choose exactly one thread: a channel or a direct conversation.")
        if channel_id:
            self._get_channel(organization_id, channel_id)
            scope = Message.objects.filter(
                organization_id=organization_id, channel_id=channel_id
            ).exclude(sender_id=actor_id)
        else:
            scope = Message.objects.filter(
                organization_id=organization_id, sender_id=user_id, recipient_id=actor_id
            )
        now = timezone.now()
        created = 0
        for message in scope.iterator():
            _, was_created = MessageRead.objects.get_or_create(
                message=message,
                user_id=actor_id,
                defaults={"read_at": now},
            )
            created += 1 if was_created else 0
        return created
