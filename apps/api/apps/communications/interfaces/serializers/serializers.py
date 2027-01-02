from __future__ import annotations

from rest_framework import serializers


def _display_name(user) -> str:
    if user is None:
        return "External"
    name = (user.get_full_name() or "").strip()
    return name or user.email or "Member"


class ChannelSummarySerializer(serializers.Serializer):
    """Serializes the dicts produced by CommunicationsService.list_channels."""

    def to_representation(self, instance) -> dict:
        if isinstance(instance, dict):
            channel = instance["channel"]
            last = instance.get("last_message") or {}
            return {
                "id": str(channel.id),
                "organization_id": str(channel.organization_id),
                "name": channel.name,
                "kind": channel.kind,
                "description": channel.description,
                "department": channel.department,
                "provider": getattr(channel, "provider", "none"),
                "external_address": getattr(channel, "external_address", ""),
                "inbound_configured": bool(
                    getattr(channel, "provider", "none") != "none"
                    and getattr(channel, "inbound_secret", "")
                ),
                "unread_count": instance.get("unread_count", 0),
                "last_message": (
                    {
                        "body": last.get("body", ""),
                        "sender_name": last.get("sender_name", ""),
                        "created_at": last.get("created_at"),
                    }
                    if last
                    else None
                ),
                "created_at": channel.created_at,
                "updated_at": channel.updated_at,
            }
        return super().to_representation(instance)


class ChannelWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=128)
    kind = serializers.ChoiceField(
        choices=["announcement", "general", "department"], required=False, default="general"
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")
    department = serializers.CharField(required=False, allow_blank=True, default="")
    provider = serializers.ChoiceField(
        choices=["none", "email", "sms"], required=False, default="none"
    )
    external_address = serializers.CharField(required=False, allow_blank=True, default="")
    inbound_secret = serializers.CharField(required=False, allow_blank=True, default="")
    provider_config = serializers.DictField(required=False, default=dict)


class MessageSerializer(serializers.Serializer):
    def to_representation(self, instance) -> dict:
        from apps.communications.infrastructure.models import Message

        if isinstance(instance, Message):
            return {
                "id": str(instance.id),
                "organization_id": str(instance.organization_id),
                "channel_id": str(instance.channel_id) if instance.channel_id else None,
                "sender_id": str(instance.sender_id) if instance.sender_id else None,
                "sender_name": _display_name(instance.sender)
                if instance.sender_id
                else (instance.external_sender or "External"),
                "sender_email": instance.sender.email if instance.sender else "",
                "recipient_id": str(instance.recipient_id) if instance.recipient_id else None,
                "recipient_name": _display_name(instance.recipient) if instance.recipient else None,
                "body": instance.body,
                "attachments": instance.attachments or [],
                "source": getattr(instance, "source", "internal"),
                "external_sender": getattr(instance, "external_sender", ""),
                "external_id": getattr(instance, "external_id", ""),
                "created_at": instance.created_at,
                "updated_at": instance.updated_at,
            }
        return super().to_representation(instance)


class MessageWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    channel_id = serializers.UUIDField(required=False, allow_null=True)
    recipient_id = serializers.UUIDField(required=False, allow_null=True)
    body = serializers.CharField()
    attachments = serializers.ListField(required=False, default=list)


class ChannelConfigSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(choices=["none", "email", "sms"], required=False)
    external_address = serializers.CharField(required=False, allow_blank=True)
    inbound_secret = serializers.CharField(required=False, allow_blank=True)
    provider_config = serializers.DictField(required=False)


class InboundMessageSerializer(serializers.Serializer):
    secret = serializers.CharField()
    sender = serializers.CharField(required=False, allow_blank=True, default="")
    body = serializers.CharField()
    source = serializers.ChoiceField(
        choices=["email", "sms", "webhook"], required=False, default="webhook"
    )
    external_id = serializers.CharField(required=False, allow_blank=True, default="")
    attachments = serializers.ListField(required=False, default=list)


class ContactSerializer(serializers.Serializer):
    def to_representation(self, instance) -> dict:
        if isinstance(instance, dict):
            return {
                "user_id": str(instance["user_id"]),
                "name": instance["name"],
                "email": instance["email"],
                "role": instance["role"],
                "unread_count": instance["unread_count"],
                "last_message_at": instance["last_message_at"],
                "last_message": instance["last_message"],
            }
        return super().to_representation(instance)


class MarkReadSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    channel_id = serializers.UUIDField(required=False, allow_null=True)
    user_id = serializers.UUIDField(required=False, allow_null=True)
