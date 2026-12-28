from __future__ import annotations

from rest_framework import serializers


class DepartmentWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=255)
    code = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    manager_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    cost_center = serializers.CharField(
        max_length=128, required=False, allow_blank=True, default=""
    )
    status = serializers.ChoiceField(
        choices=["active", "inactive"], required=False, default="active"
    )
    metadata = serializers.DictField(required=False, default=dict)


class DepartmentUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    code = serializers.CharField(max_length=64, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    manager_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    cost_center = serializers.CharField(max_length=128, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=["active", "inactive"], required=False)
    metadata = serializers.DictField(required=False)


class DepartmentSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    name = serializers.CharField()
    code = serializers.CharField()
    description = serializers.CharField()
    manager_name = serializers.CharField()
    cost_center = serializers.CharField()
    status = serializers.CharField()
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class AssetWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=255)
    asset_tag = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    category = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(
        choices=["active", "in_maintenance", "retired", "lost"], required=False, default="active"
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")
    location = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    assigned_to_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    serial_number = serializers.CharField(
        max_length=128, required=False, allow_blank=True, default=""
    )
    purchase_date = serializers.DateField(required=False, allow_null=True)
    purchase_cost = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    current_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    currency = serializers.CharField(max_length=8, required=False, default="USD")
    warranty_until = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class AssetUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    asset_tag = serializers.CharField(max_length=64, required=False, allow_blank=True)
    category = serializers.CharField(max_length=64, required=False, allow_blank=True)
    status = serializers.ChoiceField(
        choices=["active", "in_maintenance", "retired", "lost"], required=False
    )
    description = serializers.CharField(required=False, allow_blank=True)
    location = serializers.CharField(max_length=255, required=False, allow_blank=True)
    assigned_to_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    serial_number = serializers.CharField(max_length=128, required=False, allow_blank=True)
    purchase_date = serializers.DateField(required=False, allow_null=True)
    purchase_cost = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    currency = serializers.CharField(max_length=8, required=False)
    warranty_until = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.DictField(required=False)


class AssetSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    name = serializers.CharField()
    asset_tag = serializers.CharField()
    category = serializers.CharField()
    status = serializers.CharField()
    description = serializers.CharField()
    location = serializers.CharField()
    assigned_to_name = serializers.CharField()
    serial_number = serializers.CharField()
    purchase_date = serializers.DateField(allow_null=True)
    purchase_cost = serializers.DecimalField(max_digits=18, decimal_places=2)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField()
    warranty_until = serializers.DateField(allow_null=True)
    notes = serializers.CharField()
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class LicenseWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=255)
    vendor = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    license_key = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    seats_total = serializers.IntegerField(required=False, min_value=0, default=0)
    seats_used = serializers.IntegerField(required=False, min_value=0, default=0)
    cost = serializers.DecimalField(max_digits=18, decimal_places=2, required=False, default=0)
    currency = serializers.CharField(max_length=8, required=False, default="USD")
    billing_cycle = serializers.ChoiceField(
        choices=["monthly", "annual", "one_time"], required=False, default="monthly"
    )
    renewal_date = serializers.DateField(required=False, allow_null=True)
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(
        choices=["active", "expiring", "expired", "cancelled"], required=False, default="active"
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class LicenseUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    vendor = serializers.CharField(max_length=255, required=False, allow_blank=True)
    license_key = serializers.CharField(max_length=255, required=False, allow_blank=True)
    seats_total = serializers.IntegerField(required=False, min_value=0)
    seats_used = serializers.IntegerField(required=False, min_value=0)
    cost = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    currency = serializers.CharField(max_length=8, required=False)
    billing_cycle = serializers.ChoiceField(
        choices=["monthly", "annual", "one_time"], required=False
    )
    renewal_date = serializers.DateField(required=False, allow_null=True)
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    status = serializers.ChoiceField(
        choices=["active", "expiring", "expired", "cancelled"], required=False
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.DictField(required=False)


class LicenseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    name = serializers.CharField()
    vendor = serializers.CharField()
    seats_total = serializers.IntegerField()
    seats_used = serializers.IntegerField()
    cost = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField()
    billing_cycle = serializers.CharField()
    renewal_date = serializers.DateField(allow_null=True)
    owner_name = serializers.CharField()
    status = serializers.CharField()
    notes = serializers.CharField()
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ContractWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=255)
    counterparty = serializers.CharField(max_length=255)
    contract_type = serializers.ChoiceField(
        choices=["vendor", "customer", "employment", "lease", "partnership", "other"],
        required=False,
        default="vendor",
    )
    status = serializers.ChoiceField(
        choices=["draft", "active", "renewal_due", "expired", "terminated"],
        required=False,
        default="active",
    )
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    renewal_date = serializers.DateField(required=False, allow_null=True)
    value_amount = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    currency = serializers.CharField(max_length=8, required=False, default="USD")
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class ContractUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    counterparty = serializers.CharField(max_length=255, required=False)
    contract_type = serializers.ChoiceField(
        choices=["vendor", "customer", "employment", "lease", "partnership", "other"],
        required=False,
    )
    status = serializers.ChoiceField(
        choices=["draft", "active", "renewal_due", "expired", "terminated"], required=False
    )
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    renewal_date = serializers.DateField(required=False, allow_null=True)
    value_amount = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    currency = serializers.CharField(max_length=8, required=False)
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.DictField(required=False)


class ContractSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    title = serializers.CharField()
    counterparty = serializers.CharField()
    contract_type = serializers.CharField()
    status = serializers.CharField()
    start_date = serializers.DateField(allow_null=True)
    end_date = serializers.DateField(allow_null=True)
    renewal_date = serializers.DateField(allow_null=True)
    value_amount = serializers.DecimalField(max_digits=18, decimal_places=2)
    currency = serializers.CharField()
    owner_name = serializers.CharField()
    notes = serializers.CharField()
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ObjectiveWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    department = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    period = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    metric_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    target_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    current_value = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=0
    )
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    progress = serializers.IntegerField(required=False, min_value=0, max_value=100)
    status = serializers.ChoiceField(
        choices=["not_started", "on_track", "at_risk", "behind", "achieved"],
        required=False,
        allow_blank=True,
        default="",
    )
    due_date = serializers.DateField(required=False, allow_null=True)
    metadata = serializers.DictField(required=False, default=dict)


class ObjectiveUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(max_length=255, required=False, allow_blank=True)
    owner_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    period = serializers.CharField(max_length=64, required=False, allow_blank=True)
    metric_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    target_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    progress = serializers.IntegerField(required=False, min_value=0, max_value=100)
    status = serializers.ChoiceField(
        choices=["not_started", "on_track", "at_risk", "behind", "achieved"],
        required=False,
        allow_blank=True,
    )
    due_date = serializers.DateField(required=False, allow_null=True)
    metadata = serializers.DictField(required=False)


class ObjectiveSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    organization_id = serializers.UUIDField()
    title = serializers.CharField()
    description = serializers.CharField()
    department = serializers.CharField()
    owner_name = serializers.CharField()
    period = serializers.CharField()
    metric_name = serializers.CharField()
    target_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    current_value = serializers.DecimalField(max_digits=18, decimal_places=2)
    unit = serializers.CharField()
    progress = serializers.IntegerField()
    status = serializers.CharField()
    due_date = serializers.DateField(allow_null=True)
    metadata = serializers.DictField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
