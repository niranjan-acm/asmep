from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone
from rest_framework import serializers

from modules.hrms.access import is_hr
from modules.hrms.models import (
    Branch,
    Company,
    Department,
    Designation,
    DocumentType,
    EmployeeStatus,
    EmploymentType,
    Grade,
    InterviewType,
    Location,
    Qualification,
    RecruitmentSource,
    Relationship,
    Shift,
    Skill,
)

from .base import RO


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")

    def validate_incorporation_date(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("Incorporation date cannot be in the future.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for field, length in (("cin", 21), ("gstin", 15), ("pan", 10), ("tan", 10), ("currency", 3), ("country", 2)):
            if field in attrs and attrs[field]:
                value = attrs[field].upper()
                valid = value.isalpha() if field in ("country", "currency") else value.isalnum()
                if not value.isascii() or len(value) != length or not valid:
                    raise serializers.ValidationError({field: f"Enter a valid {length}-character {field.upper()}."})
                attrs[field] = value
        return attrs

    def to_representation(self, instance):
        result = super().to_representation(instance)
        request = self.context.get("request")
        if request and not is_hr(request.user):
            for key in ("cin", "gstin", "pan", "tan", "registration_number", "tax_id"):
                result.pop(key, None)
        return result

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
        read_only_fields = (*RO, "created_by", "updated_by")


class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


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


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class EmploymentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmploymentType
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class EmployeeStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeStatus
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class DocumentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentType
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class RelationshipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Relationship
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class QualificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Qualification
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class RecruitmentSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecruitmentSource
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class InterviewTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewType
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        exclude = ("tenant",)
        read_only_fields = (*RO, "created_by", "updated_by")
