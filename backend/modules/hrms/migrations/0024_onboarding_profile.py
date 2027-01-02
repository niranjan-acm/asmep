import uuid

from django.db import migrations, models


def base():
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("updated_at", models.DateTimeField(auto_now=True)),
        ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
    ]


class Migration(migrations.Migration):
    dependencies = [("hrms", "0023_onboarding_invitation")]
    operations = [
        migrations.AddField(
            "employeestatutorydetails", "aadhaar_ciphertext", models.TextField(blank=True, editable=False)
        ),
        migrations.AddField(
            "employeestatutorydetails", "identity_documents_ciphertext", models.TextField(blank=True, editable=False)
        ),
        migrations.AddField("employeeotherinformation", "special_training", models.TextField(blank=True)),
        migrations.CreateModel(
            name="OnboardingSectionProgress",
            fields=[
                *base(),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("section", models.CharField(max_length=32)),
                ("status", models.CharField(max_length=24, default="in_progress")),
                ("revision", models.PositiveIntegerField(default=1)),
                ("draft_ciphertext", models.TextField(blank=True, editable=False)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["case", "section"], name="hr_case_section")]},
        ),
        migrations.CreateModel(
            name="OnboardingSubmission",
            fields=[
                *base(),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("revision", models.PositiveIntegerField()),
                ("section_versions", models.JSONField(default=dict)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["case", "revision"], name="hr_case_submission")]},
        ),
        migrations.CreateModel(
            name="OnboardingCorrection",
            fields=[
                *base(),
                ("submission", models.ForeignKey("hrms.OnboardingSubmission", models.PROTECT)),
                ("section", models.CharField(max_length=32)),
                ("reason_ciphertext", models.TextField(editable=False)),
                ("resolved_at", models.DateTimeField(null=True, blank=True)),
            ],
        ),
    ]
