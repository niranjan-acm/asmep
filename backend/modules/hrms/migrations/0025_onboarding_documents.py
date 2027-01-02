import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0024_onboarding_profile")]
    operations = [
        migrations.CreateModel(
            name="JoiningEvidence",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("slot", models.CharField(max_length=100)),
                ("code", models.CharField(max_length=30)),
                ("version", models.PositiveIntegerField()),
                ("extension", models.CharField(max_length=6)),
                ("content", models.BinaryField()),
                ("digest", models.CharField(max_length=64)),
                ("status", models.CharField(max_length=20, default="pending")),
                ("original_seen", models.BooleanField(default=False)),
                ("reviewer", models.UUIDField(null=True, blank=True)),
                ("reason", models.TextField(blank=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["case", "slot", "version"], name="hr_onboarding_documents_key")
                ]
            },
        )
    ]
