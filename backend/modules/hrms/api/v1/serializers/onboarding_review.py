from rest_framework import serializers


class JoiningCommand(serializers.Serializer):
    op = serializers.CharField(max_length=24)
    revision = serializers.IntegerField(min_value=0)
    id = serializers.UUIDField(required=False)
    data = serializers.DictField(default=dict)
    confirmed = serializers.BooleanField(default=False)
    original = serializers.BooleanField(default=False)
    sections = serializers.ListField(child=serializers.CharField(max_length=32), default=list, max_length=16)
    reason = serializers.CharField(allow_blank=True, max_length=500, default="")
    place = serializers.CharField(max_length=100, default="")
    username = serializers.CharField(max_length=150, default="")
    kind = serializers.CharField(max_length=32, default="")
    slot = serializers.CharField(max_length=100, default="")
    code = serializers.CharField(max_length=30, default="")
    source = serializers.CharField(max_length=30, default="", allow_blank=True)
    file = serializers.FileField(required=False)
