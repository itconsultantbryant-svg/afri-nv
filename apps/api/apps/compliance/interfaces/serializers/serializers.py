from __future__ import annotations

from rest_framework import serializers

from apps.compliance.infrastructure.models import ComplianceRecord


class ComplianceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplianceRecord
        fields = "__all__"


class ComplianceRecordWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.CharField(required=False, default="policy")
    status = serializers.CharField(required=False, default="open")
    risk_level = serializers.CharField(required=False, default="medium")
    owner_name = serializers.CharField(required=False, allow_blank=True, default="")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    due_date = serializers.DateField(required=False, allow_null=True)
    review_date = serializers.DateField(required=False, allow_null=True)
    evidence_notes = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class ComplianceRecordUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False)
    status = serializers.CharField(required=False)
    risk_level = serializers.CharField(required=False)
    owner_name = serializers.CharField(required=False, allow_blank=True)
    reference = serializers.CharField(required=False, allow_blank=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    review_date = serializers.DateField(required=False, allow_null=True)
    evidence_notes = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.DictField(required=False)
