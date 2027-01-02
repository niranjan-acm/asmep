from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers

from modules.hrms.models import OfferLetter


class Filters(serializers.Serializer):
    application = serializers.UUIDField(required=False)
    status = serializers.CharField(required=False, max_length=16)
    search = serializers.CharField(required=False, max_length=120)
    page = serializers.IntegerField(default=1, min_value=1, max_value=1000000)


class Draft(serializers.Serializer):
    application = serializers.UUIDField()
    previous = serializers.UUIDField(allow_null=True)
    proposal = serializers.UUIDField()
    prefix = serializers.RegexField(r"^[A-Z0-9-]{1,24}$")
    letterhead = serializers.CharField(max_length=500)
    signatory = serializers.CharField(max_length=160)
    validity = serializers.IntegerField(min_value=1, max_value=365)
    bonus = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    introduction = serializers.CharField(max_length=2000, allow_blank=True, default="")
    address = serializers.CharField(max_length=600)
    location = serializers.CharField(max_length=200)
    designation = serializers.CharField(max_length=200)
    department = serializers.CharField(max_length=200)
    manager = serializers.CharField(max_length=200)
    offer_date = serializers.DateField()
    deadline = serializers.DateField()
    joining = serializers.DateField()
    configure = serializers.BooleanField(default=False)


@extend_schema_serializer(component_name="OfferDecision")
class Decision(serializers.Serializer):
    version = serializers.IntegerField(min_value=1)
    operation = serializers.ChoiceField(
        choices=["issue", "accept", "decline", "withdraw", "expire", "revise", "salary", "verify", "email"]
    )
    reason = serializers.CharField(max_length=600, required=False, allow_blank=True)
    signed = serializers.FileField(required=False)
    background = serializers.BooleanField(default=False)
    references = serializers.BooleanField(default=False)


class Letter(serializers.ModelSerializer):
    events = serializers.SerializerMethodField()
    verified = serializers.SerializerMethodField()

    class Meta:
        model = OfferLetter
        fields = (
            "id",
            "application",
            "reference",
            "revision",
            "status",
            "snapshot",
            "offer_date",
            "deadline",
            "joining",
            "version",
            "events",
            "verified",
        )

    def get_events(self, obj) -> list[dict]:
        return self.context["events"].get(obj.pk, [])

    def get_verified(self, obj) -> bool:
        return obj.pk in self.context["verified"]
