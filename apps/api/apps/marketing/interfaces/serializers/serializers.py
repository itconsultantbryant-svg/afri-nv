"""Marketing serializers."""

from __future__ import annotations

from rest_framework import serializers

from apps.marketing.infrastructure.models import Campaign, MarketingAsset, SetupRequest


class SetupRequestCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=160)
    email = serializers.EmailField()
    phone = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
    organization_name = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=255
    )
    plan_code = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
    team_size = serializers.ChoiceField(
        choices=SetupRequest.TeamSize.choices, required=False, default=SetupRequest.TeamSize.SOLO
    )
    message = serializers.CharField(required=False, allow_blank=True, default="", max_length=2000)
    source = serializers.CharField(
        required=False, allow_blank=True, default="website", max_length=64
    )
    pilot_interest = serializers.BooleanField(required=False, default=False)


class SetupRequestSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    status = serializers.CharField()
    created_at = serializers.DateTimeField()


class AssetWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    type = serializers.ChoiceField(choices=MarketingAsset.Type.choices)
    title = serializers.CharField(max_length=255)
    content = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(
        choices=MarketingAsset.Status.choices, required=False, default="draft"
    )
    metadata = serializers.DictField(required=False, default=dict)


class AssetUpdateSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=MarketingAsset.Type.choices, required=False)
    title = serializers.CharField(max_length=255, required=False)
    content = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=MarketingAsset.Status.choices, required=False)
    metadata = serializers.DictField(required=False)


class AssetSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    type = serializers.CharField()
    title = serializers.CharField()
    content = serializers.CharField()
    status = serializers.CharField()
    metadata = serializers.DictField()
    created_by_id = serializers.UUIDField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

    def to_representation(self, instance):  # type: ignore[no-untyped-def]
        return {
            "id": str(instance.id),
            "organization_id": str(instance.organization_id),
            "type": instance.type,
            "title": instance.title,
            "content": instance.content,
            "status": instance.status,
            "metadata": instance.metadata,
            "created_by_id": str(instance.created_by_id) if instance.created_by_id else None,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
        }


class CampaignWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    channel = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(
        choices=Campaign.Status.choices, required=False, default="draft"
    )
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    asset_id = serializers.UUIDField(required=False, allow_null=True)
    metrics = serializers.DictField(required=False, default=dict)


class CampaignUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    channel = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=Campaign.Status.choices, required=False)
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    asset_id = serializers.UUIDField(required=False, allow_null=True)
    metrics = serializers.DictField(required=False)


class CampaignSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    name = serializers.CharField()
    channel = serializers.CharField()
    status = serializers.CharField()
    scheduled_at = serializers.DateTimeField(allow_null=True)
    asset_id = serializers.UUIDField(allow_null=True)
    metrics = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

    def to_representation(self, instance):  # type: ignore[no-untyped-def]
        return {
            "id": str(instance.id),
            "organization_id": str(instance.organization_id),
            "name": instance.name,
            "channel": instance.channel,
            "status": instance.status,
            "scheduled_at": instance.scheduled_at,
            "asset_id": str(instance.asset_id) if instance.asset_id else None,
            "metrics": instance.metrics,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
        }


class GenerateSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    type = serializers.ChoiceField(choices=MarketingAsset.Type.choices)
    prompt = serializers.CharField()
    tone = serializers.CharField(required=False, allow_blank=True, default="professional")
    product_name = serializers.CharField(required=False, allow_blank=True, default="")


_META_PLATFORM_CHOICES = ["facebook", "instagram", "whatsapp"]


class SocialConnectionWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    platform = serializers.ChoiceField(choices=_META_PLATFORM_CHOICES)
    account_name = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=255
    )
    account_id = serializers.CharField(max_length=128)
    access_token = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=4096
    )
    metadata = serializers.DictField(required=False, default=dict)


class SocialPostWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    content = serializers.CharField()
    platforms = serializers.ListField(
        child=serializers.ChoiceField(choices=_META_PLATFORM_CHOICES),
        allow_empty=False,
    )
    include_whatsapp = serializers.BooleanField(required=False, default=False)
    media_urls = serializers.ListField(
        child=serializers.CharField(max_length=2048), required=False, default=list
    )
    whatsapp_to = serializers.CharField(required=False, allow_blank=True, default="", max_length=32)


class MetaOAuthConnectSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()


class MetaOAuthCallbackSerializer(serializers.Serializer):
    code = serializers.CharField(required=False, allow_blank=True, default="")
    state = serializers.CharField()
