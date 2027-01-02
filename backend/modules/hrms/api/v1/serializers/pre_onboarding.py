from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers


class CasesQuery(serializers.Serializer):
    application = serializers.UUIDField(required=False)
    page = serializers.IntegerField(min_value=1, max_value=1000000, required=False)
    search = serializers.CharField(max_length=160, required=False, allow_blank=True)
    status = serializers.CharField(max_length=24, required=False, allow_blank=True)


class Preview(serializers.Serializer):
    application = serializers.UUIDField()
    offer = serializers.UUIDField()


class Start(Preview):
    joining = serializers.DateField()
    manager = serializers.UUIDField(required=False, allow_null=True)
    employee_code = serializers.RegexField(r"^[A-Za-z0-9_-]+$", max_length=32, required=False, allow_blank=True)


@extend_schema_serializer(component_name="PreOnboardingDecision")
class Decision(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class CaseSummary(serializers.Serializer):
    id = serializers.UUIDField()
    application = serializers.UUIDField()
    employee = serializers.UUIDField()
    name = serializers.CharField()
    code = serializers.CharField()
    company = serializers.CharField()
    position = serializers.CharField()
    expected_joining = serializers.DateField()
    status = serializers.CharField()
    offer = serializers.CharField()
    annual = serializers.CharField(allow_null=True)
    revision = serializers.IntegerField()


class CasePage(serializers.Serializer):
    total = serializers.IntegerField()
    reserved = serializers.IntegerField()
    count = serializers.IntegerField()
    results = CaseSummary(many=True)


@extend_schema_serializer(component_name="PreOnboardingHistory")
class History(serializers.Serializer):
    event = serializers.CharField()
    reason = serializers.CharField()
    created_at = serializers.DateTimeField()
