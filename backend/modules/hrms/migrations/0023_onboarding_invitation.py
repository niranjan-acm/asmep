"""Separate pre-onboarding access from workforce users and role sessions."""

import uuid

from django.conf import settings
from django.db import migrations, models


def base():
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("updated_at", models.DateTimeField(auto_now=True)),
        ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
    ]


class Migration(migrations.Migration):
    dependencies = [("hrms", "0022_pre_onboarding"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="OnboardingInvitation",
            fields=[
                *base(),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT, related_name="invitations")),
                ("digest", models.CharField(max_length=64, unique=True)),
                ("recipient", models.EmailField()),
                ("status", models.CharField(max_length=16, default="pending")),
                ("expires_at", models.DateTimeField()),
                ("accepted_at", models.DateTimeField(null=True)),
                ("revoked_at", models.DateTimeField(null=True)),
                ("issued_by", models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="+")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["case"], condition=models.Q(revoked_at=None), name="hr_current_invitation"
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="OnboardingCredential",
            fields=[
                *base(),
                ("invitation", models.OneToOneField("hrms.OnboardingInvitation", models.PROTECT)),
                ("password_hash", models.CharField(max_length=256)),
            ],
        ),
        migrations.CreateModel(
            name="OnboardingSession",
            fields=[
                *base(),
                ("credential", models.ForeignKey("hrms.OnboardingCredential", models.PROTECT)),
                ("digest", models.CharField(max_length=64, unique=True)),
                ("expires_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(null=True)),
            ],
        ),
    ]
