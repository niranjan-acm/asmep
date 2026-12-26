from decimal import Decimal

from django.db import models

from kernel.common.models import SoftDeleteModel, TenantOwnedModel


class _CTCRecord(TenantOwnedModel, SoftDeleteModel):
    created_by = models.ForeignKey("accounts.User", models.PROTECT, related_name="+")
    updated_by = models.ForeignKey("accounts.User", models.PROTECT, related_name="+")

    class Meta:
        abstract = True


class CTCConfiguration(_CTCRecord):
    """Company rules in percentage points and monthly INR. Each revision gets a new version."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="ctc_configurations")
    name = models.CharField(max_length=120)
    version = models.PositiveIntegerField()
    effective_from = models.DateField()
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DRAFT)
    basic_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("50"))
    hra_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("50"))
    employee_pf_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("12"))
    employer_pf_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("12"))
    fixed_pf = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("1800"))
    esi_limit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("21000"))
    employee_esi_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("0.75"))
    employer_esi_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("3.25"))
    gratuity_percent = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("4.81"))

    class Meta:
        ordering = ["-effective_from", "-version"]
        constraints = [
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
        ]


class CTCAllowanceSlab(_CTCRecord):
    """Monthly allowance band from this inclusive gross up to the next threshold."""

    configuration = models.ForeignKey(CTCConfiguration, models.PROTECT, related_name="allowance_slabs")
    gross_from = models.DecimalField(max_digits=12, decimal_places=2)
    conveyance = models.DecimalField(max_digits=12, decimal_places=2)
    medical = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["gross_from"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "configuration", "gross_from"],
                condition=models.Q(is_deleted=False),
                name="ctc_allowance_start",
            ),
            models.CheckConstraint(
                condition=models.Q(gross_from__gte=0, conveyance__gte=0, medical__gte=0),
                name="ctc_allowance_nonnegative",
            ),
        ]


class CTCProfessionalTaxSlab(_CTCRecord):
    """Monthly PT band from this inclusive gross up to the next threshold at this location."""

    configuration = models.ForeignKey(CTCConfiguration, models.PROTECT, related_name="professional_tax_slabs")
    location = models.ForeignKey("hrms.Location", models.PROTECT, related_name="+")
    gross_from = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["location_id", "gross_from"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "configuration", "location", "gross_from"],
                condition=models.Q(is_deleted=False),
                name="ctc_pt_start",
            ),
            models.CheckConstraint(
                condition=models.Q(gross_from__gte=0, amount__gte=0),
                name="ctc_pt_nonnegative",
            ),
        ]


class CTCProposal(_CTCRecord):
    """One immutable calculation per revision. Finalization leaves the snapshot intact."""

    application = models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="ctc_proposals")
    configuration = models.ForeignKey(CTCConfiguration, models.PROTECT, related_name="proposals")
    revision = models.PositiveIntegerField()
    snapshot = models.JSONField()
    finalized_at = models.DateTimeField(null=True, blank=True)
    superseded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-revision"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "application", "revision"], name="ctc_proposal_revision"),
            models.UniqueConstraint(
                fields=["tenant", "application"],
                condition=models.Q(finalized_at__isnull=False, superseded_at__isnull=True),
                name="ctc_current_final",
            ),
        ]
