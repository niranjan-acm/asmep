from rest_framework import serializers

from modules.hrms.services.onboarding_validation import SECTIONS


class SectionCommand(serializers.Serializer):
    section = serializers.ChoiceField(choices=list(SECTIONS))
    operation = serializers.ChoiceField(choices=["draft", "complete", "skip"])
    revision = serializers.IntegerField(min_value=0)
    data = serializers.JSONField()

    def to_internal_value(self, data):
        if not isinstance(data, dict) or data.keys() - self.fields.keys():
            raise serializers.ValidationError({"detail": "Unexpected request fields."})
        return super().to_internal_value(data)
