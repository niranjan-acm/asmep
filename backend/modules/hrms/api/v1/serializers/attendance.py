from rest_framework import serializers

from modules.hrms.models import (
    Attendance,
    AttendanceRegularization,
    BiometricDevice,
    Employee,
    Location,
)

from .base import RO


class AttendanceSerializer(serializers.ModelSerializer):
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = Attendance
        exclude = ("tenant",)
        read_only_fields = [f.name for f in Attendance._meta.fields]


class RegularizationSerializer(serializers.ModelSerializer):
    employee = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects, required=False, help_text="HR only: request on behalf of"
    )
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)

    class Meta:
        model = AttendanceRegularization
        exclude = ("tenant",)
        read_only_fields = (*RO, "status", "reviewed_by", "reviewed_at", "review_note")


class DecisionSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")


class BiometricDeviceSerializer(serializers.ModelSerializer):
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects, required=False, allow_null=True)
    is_active = serializers.BooleanField(default=True)

    class Meta:
        model = BiometricDevice
        exclude = ("tenant", "key_hash")
        read_only_fields = (*RO, "last_seen_at")


class PunchRowSerializer(serializers.Serializer):
    employee_code = serializers.CharField()
    timestamp = serializers.DateTimeField(help_text="ISO-8601 WITH timezone offset")


class PunchBatchSerializer(serializers.Serializer):
    punches = PunchRowSerializer(many=True, allow_empty=False, max_length=5000)
