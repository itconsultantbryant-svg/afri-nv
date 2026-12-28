from __future__ import annotations

from rest_framework import serializers

from apps.hr.infrastructure.models import Employee, LeaveRequest


class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Employee
        fields = "__all__"


class EmployeeWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    employee_no = serializers.CharField(required=False, allow_blank=True, max_length=64)
    first_name = serializers.CharField(max_length=128)
    last_name = serializers.CharField(required=False, allow_blank=True, default="", max_length=128)
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    phone = serializers.CharField(required=False, allow_blank=True, default="", max_length=64)
    department = serializers.CharField(required=False, allow_blank=True, default="", max_length=128)
    position = serializers.CharField(required=False, allow_blank=True, default="", max_length=128)
    employment_type = serializers.CharField(required=False, default="full_time")
    status = serializers.CharField(required=False, default="active")
    hire_date = serializers.DateField(required=False, allow_null=True)
    contract_end_date = serializers.DateField(required=False, allow_null=True)
    salary = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, allow_null=True
    )
    currency = serializers.CharField(required=False, default="USD", max_length=8)
    emergency_contact = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class EmployeeUpdateSerializer(serializers.Serializer):
    employee_no = serializers.CharField(required=False, max_length=64)
    first_name = serializers.CharField(required=False, max_length=128)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=128)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=64)
    department = serializers.CharField(required=False, allow_blank=True, max_length=128)
    position = serializers.CharField(required=False, allow_blank=True, max_length=128)
    employment_type = serializers.CharField(required=False)
    status = serializers.CharField(required=False)
    hire_date = serializers.DateField(required=False, allow_null=True)
    contract_end_date = serializers.DateField(required=False, allow_null=True)
    salary = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, allow_null=True
    )
    currency = serializers.CharField(required=False, max_length=8)
    emergency_contact = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.DictField(required=False)


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_department = serializers.CharField(source="employee.department", read_only=True)

    class Meta:
        model = LeaveRequest
        fields = "__all__"


class LeaveWriteSerializer(serializers.Serializer):
    organization_id = serializers.UUIDField(required=False)
    employee_id = serializers.UUIDField()
    leave_type = serializers.CharField(required=False, default="annual")
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    days = serializers.DecimalField(max_digits=6, decimal_places=1, required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class LeaveDecisionSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")
