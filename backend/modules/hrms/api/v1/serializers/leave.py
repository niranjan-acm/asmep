from rest_framework import serializers

from modules.hrms.models import Company, Employee, Holiday, LeaveBalance, LeaveRequest, LeaveType

from .base import RO


class LeaveTypeSerializer(serializers.ModelSerializer):
    annual_quota = serializers.DecimalField(max_digits=5, decimal_places=1, min_value=0, required=False)
    max_carry_forward = serializers.DecimalField(max_digits=5, decimal_places=1, min_value=0, required=False)

    class Meta:
        model = LeaveType
        exclude = ("tenant",)
        read_only_fields = RO


class HolidaySerializer(serializers.ModelSerializer):
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects)

    class Meta:
        model = Holiday
        exclude = ("tenant",)
        read_only_fields = RO


class LeaveBalanceSerializer(serializers.ModelSerializer):
    available = serializers.DecimalField(max_digits=5, decimal_places=1, read_only=True)
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)

    class Meta:
        model = LeaveBalance
        exclude = ("tenant",)
        read_only_fields = [f.name for f in LeaveBalance._meta.fields]


class AllocateSerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, required=False)


class LeaveRequestSerializer(serializers.ModelSerializer):
    contact = serializers.CharField(max_length=120, write_only=True, required=False, allow_blank=True)
    handover = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    leave_type = serializers.PrimaryKeyRelatedField(queryset=LeaveType.objects)
    upload = serializers.FileField(write_only=True, required=False)
    part = serializers.ChoiceField(choices=["full", "am", "pm"], required=False)
    employee = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects, required=False, help_text="HR only: apply on behalf of"
    )
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    leave_type_name = serializers.CharField(source="leave_type.name", read_only=True)

    class Meta:
        model = LeaveRequest
        exclude = ("tenant",)
        read_only_fields = (
            *RO,
            "days",
            "status",
            "decided_by",
            "decided_at",
            "decision_note",
            "stages",
            "level",
            "returned",
            "paid",
        )
