"""Reserve codes and link signed offers to draft employees."""

import uuid

from django.db import migrations, models


def base():
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("updated_at", models.DateTimeField(auto_now=True)),
        ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
    ]


def preserve_codes(apps, schema_editor):
    db = schema_editor.connection.alias
    employees = apps.get_model("hrms", "Employee")._base_manager.using(db)
    claims = apps.get_model("hrms", "EmployeeCodeReservation")._base_manager.using(db)
    for tenant, code in employees.values_list("tenant_id", "employee_code").iterator():
        if code.strip():
            claims.get_or_create(tenant_id=tenant, code=code.strip().upper())


class Migration(migrations.Migration):
    dependencies = [("hrms", "0021_offer_management")]
    operations = [
        migrations.AlterField(
            "employee",
            "status",
            models.CharField(
                max_length=20,
                choices=[
                    ("pre_onboarding", "Pre-Onboarding"),
                    ("not_joined", "Not joined"),
                    ("probation", "Probation"),
                    ("active", "Active"),
                    ("on_notice", "On notice"),
                    ("resigned", "Resigned"),
                    ("terminated", "Terminated"),
                ],
                default="active",
            ),
        ),
        migrations.AlterField(
            "applicant",
            "status",
            models.CharField(
                max_length=12,
                choices=[
                    ("applied", "Applied"),
                    ("screening", "Screening"),
                    ("shortlisted", "Shortlisted"),
                    ("hold", "On hold"),
                    ("selected", "Selected"),
                    ("withdrawn", "Withdrawn"),
                    ("interview", "Interview"),
                    ("offered", "Offered"),
                    ("onboarding", "Pre-Onboarding"),
                    ("hired", "Hired"),
                    ("rejected", "Rejected"),
                ],
                default="applied",
            ),
        ),
        migrations.CreateModel(
            name="EmployeeCodeSequence",
            fields=[
                *base(),
                ("prefix", models.CharField(max_length=12, default="AS")),
                ("next_number", models.PositiveBigIntegerField(default=1)),
                ("width", models.PositiveSmallIntegerField(default=4)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant"], name="hr_employee_sequence_tenant")]},
        ),
        migrations.CreateModel(
            name="EmployeeCodeReservation",
            fields=[
                *base(),
                ("code", models.CharField(max_length=32)),
            ],
            options={
                "constraints": [models.UniqueConstraint(fields=["tenant", "code"], name="hr_employee_code_reserved")]
            },
        ),
        migrations.RunPython(preserve_codes, migrations.RunPython.noop),
        migrations.CreateModel(
            name="OnboardingCase",
            fields=[
                *base(),
                ("application", models.OneToOneField("hrms.Applicant", models.PROTECT, related_name="onboarding_case")),
                ("employee", models.OneToOneField("hrms.Employee", models.PROTECT, related_name="onboarding_case")),
                ("offer", models.OneToOneField("hrms.OfferLetter", models.PROTECT)),
                ("proposal", models.ForeignKey("hrms.CTCProposal", models.PROTECT)),
                ("reservation", models.OneToOneField("hrms.EmployeeCodeReservation", models.PROTECT)),
                ("expected_joining", models.DateField()),
                ("status", models.CharField(max_length=24, default="initiated")),
                ("candidate_revision", models.PositiveIntegerField(null=True)),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, null=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=["tenant", "candidate"],
                        condition=~models.Q(status__in=["cancelled", "no_show"]),
                        name="hr_active_candidate_case",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="OnboardingHistory",
            fields=[
                *base(),
                ("case", models.ForeignKey("hrms.OnboardingCase", models.PROTECT, related_name="events")),
                ("actor_id", models.UUIDField()),
                ("event", models.CharField(max_length=24)),
                ("reason", models.CharField(max_length=500, blank=True)),
            ],
        ),
    ]
