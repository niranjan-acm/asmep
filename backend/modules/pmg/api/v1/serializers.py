from rest_framework import serializers

from modules.pmg.models import Project


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "code",
            "name",
            "description",
            "status",
            "start_date",
            "end_date",
            "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]


class ProjectMasterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        exclude = ("tenant", "deleted_at", "is_deleted")
        read_only_fields = ("id", "created_by", "updated_by", "created_at", "updated_at")
