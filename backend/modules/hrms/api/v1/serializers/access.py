from rest_framework import serializers

from modules.hrms.access import RIGHTS


class RoleSerializer(serializers.Serializer):
    id = serializers.UUIDField(required=False)
    name = serializers.CharField(max_length=80)
    permissions = serializers.ListField(child=serializers.ChoiceField(choices=RIGHTS))


class GrantSerializer(serializers.Serializer):
    roles = serializers.ListField(child=serializers.UUIDField())
    permissions = serializers.ListField(child=serializers.ChoiceField(choices=RIGHTS))
    expires_at = serializers.DateTimeField(allow_null=True, required=False)


class CatalogSerializer(serializers.Serializer):
    roles = RoleSerializer(many=True)
    permissions = serializers.DictField(child=serializers.CharField())


class PasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
