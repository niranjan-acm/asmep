from drf_spectacular.utils import extend_schema_serializer
from rest_framework import serializers


class InvitationCommand(serializers.Serializer):
    operation = serializers.ChoiceField(choices=["send", "resend", "revoke"])


class Setup(serializers.Serializer):
    token = serializers.CharField(max_length=160, write_only=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


@extend_schema_serializer(component_name="OnboardingPortalLogin")
class Login(serializers.Serializer):
    login = serializers.CharField(max_length=100)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class ChangePassword(serializers.Serializer):
    current = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
