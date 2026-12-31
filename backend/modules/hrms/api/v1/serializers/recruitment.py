from django.urls import reverse
from rest_framework import serializers

from modules.hrms.models import (
    Applicant,
    Company,
    Department,
    Designation,
    Employee,
    JobPosting,
    Location,
    Shift,
    Skill,
)

from .base import RO


class VacancyChoiceSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    company = serializers.UUIDField(allow_null=True, required=False)
    branch = serializers.UUIDField(allow_null=True, required=False)
    code = serializers.CharField(required=False)


class VacancyChoicesSerializer(serializers.Serializer):
    company = VacancyChoiceSerializer(many=True)
    branch = VacancyChoiceSerializer(many=True)
    department = VacancyChoiceSerializer(many=True)
    designation = VacancyChoiceSerializer(many=True)
    location = VacancyChoiceSerializer(many=True)
    grade = VacancyChoiceSerializer(many=True)
    employment_type_master = VacancyChoiceSerializer(many=True)
    qualification = VacancyChoiceSerializer(many=True)
    skills = VacancyChoiceSerializer(many=True)
    hiring_manager = VacancyChoiceSerializer(many=True)


class InternalJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobPosting
        fields = (
            "id",
            "vacancy_code",
            "title",
            "status",
            "description",
            "requirements",
            "responsibilities",
            "openings",
            "department",
            "location",
            "employment_type",
            "closes_on",
        )


class JobPostingSerializer(serializers.ModelSerializer):
    skills = serializers.PrimaryKeyRelatedField(queryset=Skill.objects, many=True, required=False, write_only=True)
    skill_ids = serializers.SerializerMethodField()
    filled = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()

    def get_skill_ids(self, obj) -> list[str]:
        return [str(link.skill_id) for link in obj.skill_links.all() if link.is_active]

    def get_filled(self, obj) -> int:
        if not hasattr(obj, "hired_count"):
            obj.hired_count = obj.applicants.filter(status=Applicant.Status.HIRED).count()
        return obj.hired_count

    reserved = serializers.SerializerMethodField()

    def get_reserved(self, obj) -> int:
        if not hasattr(obj, "reserved_count"):
            obj.reserved_count = obj.applicants.filter(status=Applicant.Status.ONBOARDING).count()
        return obj.reserved_count

    def get_remaining(self, obj) -> int:
        return max(0, obj.openings - self.get_filled(obj) - self.get_reserved(obj))

    class Meta:
        model = JobPosting
        exclude = ("tenant",)
        read_only_fields = (*RO, "vacancy_code", "status", "opened_at", "closed_at")


class ApplicantSerializer(serializers.ModelSerializer):
    job = serializers.PrimaryKeyRelatedField(queryset=JobPosting.objects)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.resume:
            data["resume"] = reverse("applicant-download", args=[instance.pk])
        return data

    class Meta:
        model = Applicant
        exclude = ("tenant",)
        read_only_fields = (*RO, "status", "held_from", "employee", "candidate", "resume_version")


class MoveSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=Applicant.Status.choices)


class HireSerializer(serializers.Serializer):
    employee_code = serializers.CharField(max_length=32, required=False, allow_blank=True)
    date_of_joining = serializers.DateField()
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects)
    department = serializers.PrimaryKeyRelatedField(queryset=Department.objects, required=False)
    designation = serializers.PrimaryKeyRelatedField(queryset=Designation.objects, required=False)
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects, required=False)
    shift = serializers.PrimaryKeyRelatedField(queryset=Shift.objects, required=False)
    reports_to = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, required=False)
    employment_type = serializers.ChoiceField(choices=Employee.EmploymentType.choices, required=False)
