from rest_framework import serializers

from modules.hrms.access import RIGHTS
from modules.hrms.models import ScopedRole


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
    scoped_permissions = serializers.ListField(child=serializers.CharField())
    permissions = serializers.DictField(child=serializers.CharField())


class PasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)


class ScopeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    role = serializers.UUIDField(
        source="role_id",
    )
    scope = serializers.ChoiceField(choices=ScopedRole.Scope.choices)
    company = serializers.UUIDField(source="company_id", required=False, allow_null=True)
    department = serializers.UUIDField(source="department_id", required=False, allow_null=True)
    valid_from = serializers.DateTimeField(required=False)
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
    role_name = serializers.CharField(source="role.name", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True, allow_null=True)
    department_name = serializers.CharField(source="department.name", read_only=True, allow_null=True)


class RevokeSerializer(serializers.Serializer):
    grant_id = serializers.UUIDField()


class ResetCodeSerializer(serializers.Serializer):
    token = serializers.CharField(read_only=True)


class RedeemSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    token = serializers.CharField(max_length=128, write_only=True)
    new_password = serializers.CharField(trim_whitespace=False, max_length=256, write_only=True)


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    actor = serializers.CharField()
    action = serializers.CharField()
    entity = serializers.CharField()
    target = serializers.CharField()
    created_at = serializers.DateTimeField()


class DashboardSerializer(serializers.Serializer):
    active_logins = serializers.IntegerField()
    missing_logins = serializers.IntegerField()
    roles = serializers.IntegerField()
    scoped_grants = serializers.IntegerField()
    events = EventSerializer(many=True)
