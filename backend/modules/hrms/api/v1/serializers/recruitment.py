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
)

from .base import RO


class JobPostingSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobPosting
        exclude = ("tenant",)
        read_only_fields = (*RO, "status", "opened_at")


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
        read_only_fields = (*RO, "status", "employee")


class MoveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Applicant.Status.choices)


class HireSerializer(serializers.Serializer):
    employee_code = serializers.CharField(max_length=32)
    date_of_joining = serializers.DateField()
    company = serializers.PrimaryKeyRelatedField(queryset=Company.objects)
    department = serializers.PrimaryKeyRelatedField(queryset=Department.objects, required=False)
    designation = serializers.PrimaryKeyRelatedField(queryset=Designation.objects, required=False)
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects, required=False)
    shift = serializers.PrimaryKeyRelatedField(queryset=Shift.objects, required=False)
    reports_to = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, required=False)
    employment_type = serializers.ChoiceField(choices=Employee.EmploymentType.choices, default="full_time")
