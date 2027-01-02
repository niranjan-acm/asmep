from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from modules.hrms.models import (
    Applicant,
    ApplicationHistory,
    Employee,
    InterviewFeedback,
    InterviewSchedule,
    InterviewType,
)


class ApplicationSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="job.title")
    company = serializers.UUIDField(source="job.company_id", allow_null=True)

    class Meta:
        model = Applicant
        fields = ("id", "full_name", "email", "job", "title", "company", "status", "held_from", "created_at", "source")


@extend_schema_serializer(component_name="InterviewApplicationHistory")
class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationHistory
        fields = ("id", "stage", "event", "actor_id", "created_at", "reason")


class SlotInput(serializers.Serializer):
    kind = serializers.PrimaryKeyRelatedField(queryset=InterviewType.objects)
    panel = serializers.PrimaryKeyRelatedField(queryset=Employee.objects, many=True, allow_empty=False)
    coordinator = serializers.PrimaryKeyRelatedField(queryset=Employee.objects)
    starts_at = serializers.DateTimeField()
    duration = serializers.IntegerField(min_value=10, max_value=480)
    mode = serializers.ChoiceField(choices=("online", "offline", "telephone"))
    venue = serializers.CharField(max_length=500)
    instructions = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class NewSlotInput(SlotInput):
    application = serializers.PrimaryKeyRelatedField(queryset=Applicant.objects)


class CancelInput(serializers.Serializer):
    reason = serializers.CharField(max_length=1000)


class DeliveryInput(serializers.Serializer):
    attempt = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=("sent", "failed", "retry"))


class FeedbackSerializer(serializers.ModelSerializer):
    recommendation = serializers.ChoiceField(choices=("select", "reject", "hold", "next_round"))
    remarks = serializers.CharField(max_length=3000)

    class Meta:
        model = InterviewFeedback
        fields = ("technical", "communication", "experience", "problem_solving", "overall", "recommendation", "remarks")


class PanelSchedule(serializers.ModelSerializer):
    candidate = serializers.CharField(source="round.application.full_name")
    title = serializers.CharField(source="round.application.job.title")
    number = serializers.IntegerField(source="round.number")
    type_name = serializers.CharField(source="round.kind.type_name")
    contact = serializers.CharField(source="coordinator.full_name")
    panel = serializers.SerializerMethodField()

    def get_panel(self, obj) -> list[dict]:
        return [
            {
                "id": member.employee_id,
                "name": member.employee.full_name,
                "feedback": FeedbackSerializer(member.feedback).data if hasattr(member, "feedback") else None,
            }
            for member in obj.visible_panel
        ]

    class Meta:
        model = InterviewSchedule
        fields = (
            "id",
            "candidate",
            "title",
            "number",
            "type_name",
            "starts_at",
            "ends_at",
            "mode",
            "venue",
            "instructions",
            "status",
            "revision",
            "contact",
            "panel",
        )


class ScheduleSerializer(PanelSchedule):
    application = serializers.UUIDField(source="round.application_id")
    company = serializers.UUIDField(source="round.application.job.company_id")
    kind = serializers.UUIDField(source="round.kind_id")
    invitations = serializers.SerializerMethodField()

    def get_invitations(self, obj) -> list[dict]:
        return [
            {"attempt": row.attempt, "status": row.status, "message": row.message}
            for row in sorted(obj.invitations.all(), key=lambda item: -item.attempt)
        ]

    class Meta(PanelSchedule.Meta):
        fields = (*PanelSchedule.Meta.fields, "application", "company", "kind", "coordinator", "invitations")
