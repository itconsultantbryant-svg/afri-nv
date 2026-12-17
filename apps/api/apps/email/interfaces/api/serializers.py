from __future__ import annotations

from rest_framework import serializers


class GmailOrgSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()


class GmailCallbackSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    code = serializers.CharField()


class GmailSendSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    to = serializers.EmailField()
    subject = serializers.CharField(max_length=255)
    body = serializers.CharField()
    cc = serializers.CharField(required=False, allow_blank=True, default="")
    thread_id = serializers.CharField(required=False, allow_blank=True, default="")
    in_reply_to = serializers.CharField(required=False, allow_blank=True, default="")
    references = serializers.CharField(required=False, allow_blank=True, default="")
    reply_to_message_id = serializers.CharField(required=False, allow_blank=True, default="")


class GmailDraftSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField()
    message_id = serializers.CharField(required=False, allow_blank=True, default="")
    subject = serializers.CharField(required=False, allow_blank=True, default="")
    instructions = serializers.CharField(required=False, allow_blank=True, default="")
