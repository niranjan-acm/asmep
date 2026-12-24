from rest_framework import serializers

from modules.hrms.models import (
    Candidate,
    CandidateExperience,
    CandidateQualification,
    Language,
    Skill,
)


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateQualification
        fields = ("qualification", "institute", "passing_year")


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CandidateExperience
        fields = ("employer", "position", "started_on", "ended_on")


class CandidateSummary(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = ("id", "first_name", "middle_name", "last_name", "phone", "email", "submitted", "current_company")


class CandidateInput(serializers.ModelSerializer):
    skills = serializers.PrimaryKeyRelatedField(queryset=Skill.objects, many=True)
    languages = serializers.PrimaryKeyRelatedField(queryset=Language.objects, many=True)
    education = EducationSerializer(many=True, max_length=30)
    experience = ExperienceSerializer(many=True, max_length=50)
    reviewed = serializers.BooleanField()
    submit = serializers.BooleanField()
    duplicates_reviewed = serializers.BooleanField(default=False)

    class Meta:
        model = Candidate
        exclude = ("tenant", "id", "created_at", "updated_at", "submitted")


class CandidateDetail(serializers.ModelSerializer):
    education = serializers.SerializerMethodField()
    experience = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    languages = serializers.SerializerMethodField()
    resumes = serializers.SerializerMethodField()
    applications = serializers.SerializerMethodField()

    def get_education(self, obj) -> list[dict]:
        return EducationSerializer(obj.education.filter(revision=obj.revision), many=True).data

    def get_experience(self, obj) -> list[dict]:
        return ExperienceSerializer(obj.experience.filter(revision=obj.revision), many=True).data

    def get_skills(self, obj) -> list[str]:
        return [str(row.skill_id) for row in obj.skills.filter(revision=obj.revision)]

    def get_languages(self, obj) -> list[str]:
        return [str(row.language_id) for row in obj.languages.filter(revision=obj.revision)]

    def get_resumes(self, obj) -> list[dict]:
        return list(obj.resumes.order_by("-version").values("id", "version", "extension", "created_at"))

    def get_applications(self, obj) -> list[dict]:
        return list(obj.applications.values("id", "job_id", "job__title", "status", "resume_version_id"))

    class Meta:
        model = Candidate
        exclude = ("tenant",)


class ResumeInput(serializers.Serializer):
    resume = serializers.FileField()


class CandidateEnvelope(serializers.Serializer):
    payload = CandidateInput()
    resume = serializers.FileField(required=False)


class DuplicateInput(serializers.Serializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=25)
    exclude = serializers.UUIDField(required=False)
