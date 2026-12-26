"""Add versioned CTC configuration and monthly salary bands."""

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import migrations, models


def _record_fields():
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("updated_at", models.DateTimeField(auto_now=True)),
        ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
        ("is_deleted", models.BooleanField(default=False)),
        ("deleted_at", models.DateTimeField(null=True, blank=True)),
        ("created_by", models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="+")),
        ("updated_by", models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="+")),
    ]


class Migration(migrations.Migration):
    dependencies = [
        ("hrms", "0018_interview_management"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CTCConfiguration",
            fields=[
                *_record_fields(),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="ctc_configurations")),
                ("name", models.CharField(max_length=120)),
                ("version", models.PositiveIntegerField()),
                ("effective_from", models.DateField()),
                (
                    "status",
                    models.CharField(
                        max_length=8,
                        choices=[("draft", "Draft"), ("active", "Active"), ("inactive", "Inactive")],
                        default="draft",
                    ),
                ),
                ("basic_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("50"))),
                ("hra_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("50"))),
                ("employee_pf_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("12"))),
                ("employer_pf_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("12"))),
                ("fixed_pf", models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1800"))),
                ("esi_limit", models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("21000"))),
                ("employee_esi_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("0.75"))),
                ("employer_esi_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("3.25"))),
                ("gratuity_percent", models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("4.81"))),
            ],
            options={
                "ordering": ["-effective_from", "-version"],
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "company", "version"], name="ctc_company_version"),
                    models.UniqueConstraint(
                        fields=["tenant", "company", "effective_from"],
                        condition=models.Q(status="active", is_deleted=False),
                        name="ctc_active_start",
                    ),
                    models.CheckConstraint(condition=models.Q(version__gte=1), name="ctc_positive_version"),
                    models.CheckConstraint(
                        condition=models.Q(status__in=["draft", "active", "inactive"]),
                        name="ctc_valid_status",
                    ),
                    models.CheckConstraint(
                        condition=(
                            models.Q(basic_percent__range=(0, 100))
                            & models.Q(hra_percent__range=(0, 100))
                            & models.Q(employee_pf_percent__range=(0, 100))
                            & models.Q(employer_pf_percent__range=(0, 100))
                            & models.Q(employee_esi_percent__range=(0, 100))
                            & models.Q(employer_esi_percent__range=(0, 100))
                            & models.Q(gratuity_percent__range=(0, 100))
                        ),
                        name="ctc_percent_bounds",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(fixed_pf__gte=0, esi_limit__gte=0),
                        name="ctc_nonnegative_amounts",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="CTCAllowanceSlab",
            fields=[
                *_record_fields(),
                (
                    "configuration",
                    models.ForeignKey("hrms.CTCConfiguration", models.PROTECT, related_name="allowance_slabs"),
                ),
                ("gross_from", models.DecimalField(max_digits=12, decimal_places=2)),
                ("conveyance", models.DecimalField(max_digits=12, decimal_places=2)),
                ("medical", models.DecimalField(max_digits=12, decimal_places=2)),
            ],
            options={
                "ordering": ["gross_from"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=["tenant", "configuration", "gross_from"],
                        condition=models.Q(is_deleted=False),
                        name="ctc_allowance_start",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(gross_from__gte=0, conveyance__gte=0, medical__gte=0),
                        name="ctc_allowance_nonnegative",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="CTCProfessionalTaxSlab",
            fields=[
                *_record_fields(),
                (
                    "configuration",
                    models.ForeignKey("hrms.CTCConfiguration", models.PROTECT, related_name="professional_tax_slabs"),
                ),
                ("location", models.ForeignKey("hrms.Location", models.PROTECT, related_name="+")),
                ("gross_from", models.DecimalField(max_digits=12, decimal_places=2)),
                ("amount", models.DecimalField(max_digits=12, decimal_places=2)),
            ],
            options={
                "ordering": ["location_id", "gross_from"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=["tenant", "configuration", "location", "gross_from"],
                        condition=models.Q(is_deleted=False),
                        name="ctc_pt_start",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(gross_from__gte=0, amount__gte=0),
                        name="ctc_pt_nonnegative",
                    ),
                ],
            },
        ),
    ]
