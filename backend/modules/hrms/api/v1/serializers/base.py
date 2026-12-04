from rest_framework import serializers

RO = ("id", "created_at", "updated_at")


class TenantModelSerializer(serializers.ModelSerializer):
    """`tenant` is never exposed or writable: it always comes from the request context."""

    class Meta:
        exclude = ("tenant",)
        read_only_fields = RO
