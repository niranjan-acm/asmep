"""Employee verification, assignments and employment changes."""

from django.db import models

from kernel.common.models import MasterRecord

from .profile import EmployeeSection


class EmployeeStatutoryDetails(MasterRecord):
    employee = models.OneToOneField("hrms.Employee", on_delete=models.PROTECT)
    uan_ciphertext = models.TextField(blank=True, editable=False)
    pf_member_id_ciphertext = models.TextField(blank=True, editable=False)
    esi_insurance_no_ciphertext = models.TextField(blank=True, editable=False)
    pan_ciphertext = models.TextField(blank=True, editable=False)
    aadhaar_ciphertext = models.TextField(blank=True, editable=False)
    identity_documents_ciphertext = models.TextField(blank=True, editable=False)
    pf_applicable = models.BooleanField(null=True, blank=True)
    esi_applicable = models.BooleanField(null=True, blank=True)
    pt_jurisdiction = models.CharField(max_length=100, blank=True)
    tax_regime_code = models.CharField(max_length=50, blank=True)
    verification_status = models.CharField(max_length=20, default="pending", editable=False)
    verified_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, null=True, blank=True, related_name="+", editable=False
    )
    verified_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        db_table = "employee_statutory_details"


class EmployeeReference(EmployeeSection):
    name = models.CharField(max_length=200)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    designation = models.CharField(max_length=150, blank=True)
    organization = models.CharField(max_length=200, blank=True)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_reference"


class EmployeeOtherInformation(MasterRecord):
    employee = models.OneToOneField("hrms.Employee", on_delete=models.PROTECT)
    hobbies_interests = models.TextField(blank=True)
    special_training = models.TextField(blank=True)
    computer_proficiency = models.TextField(blank=True)
    thesis_project = models.TextField(blank=True)
    additional_information = models.TextField(blank=True)
    previously_applied = models.BooleanField(null=True, blank=True)
    previous_applied_position = models.CharField(max_length=150, blank=True)
    # Restricted questions remain disabled until the collection policy is approved.
    is_convicted = models.BooleanField(null=True, blank=True, editable=False)
    conviction_details_ciphertext = models.TextField(blank=True, editable=False)
    has_major_illness = models.BooleanField(null=True, blank=True, editable=False)
    illness_details_ciphertext = models.TextField(blank=True, editable=False)

    class Meta:
        db_table = "employee_other_information"


class EmployeeDeclaration(MasterRecord):
    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT)
    declaration_text = models.TextField()
    declaration_version = models.CharField(max_length=20)
    declaration_date = models.DateField()
    declaration_place = models.CharField(max_length=150)
    signature_document = models.ForeignKey("hrms.EmployeeDocument", on_delete=models.PROTECT)
    is_accepted = models.BooleanField(default=True)
    accepted_at = models.DateTimeField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "employee_declaration"
        constraints = [
            models.UniqueConstraint(fields=["employee", "declaration_version"], name="hr_declaration_version")
        ]


class EmployeeProjectAssignment(EmployeeSection):
    project_id = models.UUIDField()
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)
    allocation_percent = models.PositiveSmallIntegerField(default=100)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_project_assignment"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.CheckConstraint(
                condition=models.Q(allocation_percent__gt=0, allocation_percent__lte=100), name="hr_allocation_range"
            ),
        ]


class EmploymentChange(MasterRecord):
    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT)
    effective_date = models.DateField()
    previous = models.JSONField(default=dict, blank=True)
    current = models.JSONField()

    class Meta:
        abstract = True


class EmployeeEmploymentHistory(EmploymentChange):
    class Meta:
        db_table = "employee_employment_history"


class EmployeeStatusHistory(EmploymentChange):
    class Meta:
        db_table = "employee_status_history"
