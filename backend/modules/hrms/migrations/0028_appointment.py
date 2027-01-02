import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0027_onboarding_review")]
    operations = [
        migrations.CreateModel(
            name="AppointmentLetter",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT)),
                ("reference", models.CharField(max_length=128, unique=True)),
                ("revision", models.PositiveIntegerField()),
                ("status", models.CharField(max_length=16, default="draft")),
                ("word", models.BinaryField()),
                ("pdf", models.BinaryField()),
                ("signed", models.BinaryField(null=True, blank=True)),
                ("previewed_by", models.UUIDField(null=True, blank=True)),
                ("issued_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["case", "revision"], name="hr_appointment_key")]},
        )
    ]
