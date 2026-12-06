"""Analytics serializers."""

from __future__ import annotations

from rest_framework import serializers

from apps.analytics.models import PublicEvent


class PublicEventCreateSerializer(serializers.Serializer):
    name = serializers.ChoiceField(choices=PublicEvent.Name.choices)
    path = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    plan_code = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
    session_id = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
    referrer_host = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=255
    )
    metadata = serializers.DictField(required=False, default=dict)
