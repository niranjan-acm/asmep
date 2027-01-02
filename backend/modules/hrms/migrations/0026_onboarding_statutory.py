import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0025_onboarding_documents")]
    operations = [
        migrations.CreateModel(
            name="JoiningForm",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("kind", models.CharField(max_length=8)),
                ("version", models.PositiveIntegerField()),
                ("completed", models.BooleanField(default=False)),
                ("payload", models.TextField()),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["case", "kind", "version"], name="hr_onboarding_statutory_key")
                ]
            },
        )
    ]
