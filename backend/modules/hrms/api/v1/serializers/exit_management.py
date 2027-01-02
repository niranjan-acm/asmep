from rest_framework import serializers


class ExitManagementCommand(serializers.Serializer):
    menu = serializers.CharField(max_length=80)
    op = serializers.CharField(max_length=32)
    company = serializers.UUIDField(required=False)
    payload = serializers.DictField(required=False)


class ExitManagementResult(serializers.Serializer):
    company = serializers.UUIDField(required=False)
    companies = serializers.ListField(required=False)
    today = serializers.DateField(required=False)
    commands = serializers.DictField(required=False)
    choices = serializers.DictField(required=False)
    rows = serializers.ListField(child=serializers.DictField(), required=False)
    history = serializers.ListField(child=serializers.DictField(), required=False)
    filename = serializers.CharField(required=False)
    data = serializers.CharField(required=False)
    ok = serializers.BooleanField(required=False)
    items = serializers.ListField(required=False)
    cards = serializers.DictField(required=False)
    manager = serializers.BooleanField(required=False)
