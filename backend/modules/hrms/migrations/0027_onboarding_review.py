import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0026_onboarding_statutory")]
    operations = [
        migrations.CreateModel(
            name="JoiningReview",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("stage", models.CharField(max_length=24, default="editing")),
                ("revision", models.PositiveIntegerField(default=0)),
                ("settings_ciphertext", models.TextField(blank=True)),
                ("acceptance_ciphertext", models.TextField(blank=True)),
                ("joined_on", models.DateField(null=True, blank=True)),
                ("reviewer", models.UUIDField(null=True, blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["case"], name="hr_onboarding_review_key")]},
        )
    ]
