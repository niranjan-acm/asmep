from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from rest_framework import serializers

from modules.hrms.models import Company, Department, Designation, Location, Shift

from .base import RO


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        exclude = ("tenant",)
        read_only_fields = RO

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise serializers.ValidationError("Unknown timezone (use e.g. Asia/Kolkata).") from exc
        return value

    def validate_weekly_off_days(self, value):
        if not isinstance(value, list) or any(not isinstance(d, int) or not 0 <= d <= 6 for d in value):
            raise serializers.ValidationError("Use a list of weekday numbers 0 (Mon) to 6 (Sun).")
        return sorted(set(value))


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        exclude = ("tenant",)
        read_only_fields = RO


class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        exclude = ("tenant",)
        read_only_fields = RO


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        exclude = ("tenant",)
        read_only_fields = RO


class ShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        exclude = ("tenant",)
        read_only_fields = RO

    def validate(self, attrs):
        full = attrs.get("full_day_minutes", getattr(self.instance, "full_day_minutes", 480))
        half = attrs.get("half_day_minutes", getattr(self.instance, "half_day_minutes", 240))
        if half > full:
            raise serializers.ValidationError("half_day_minutes cannot exceed full_day_minutes.")
        return attrs
