from __future__ import annotations

from rest_framework import serializers


class IntegrationConnectSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    provider = serializers.CharField(max_length=64)
    config = serializers.DictField(required=False, default=dict)
    credentials = serializers.DictField(required=False, default=dict)


class IntegrationEventSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    provider = serializers.CharField(read_only=True)
    event_type = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    metadata = serializers.DictField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
