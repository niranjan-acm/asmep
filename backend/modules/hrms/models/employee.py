import uuid

from django.conf import settings
from django.db import models

from kernel.common.models import SoftDeleteModel, TenantOwnedModel


def employee_profile_photo_path(instance, filename: str) -> str:
    return f"hrms/{instance.tenant_id}/employees/{instance.id}/profile-photo/{uuid.uuid4().hex}_{filename}"


class Employee(TenantOwnedModel, SoftDeleteModel):
    class Status(models.TextChoices):
        PRE_ONBOARDING = "pre_onboarding", "Pre-Onboarding"
        NOT_JOINED = "not_joined", "Not joined"
        PROBATION = "probation", "Probation"
        ACTIVE = "active", "Active"
        ON_NOTICE = "on_notice", "On notice"
        RESIGNED = "resigned", "Resigned"
        TERMINATED = "terminated", "Terminated"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full time"
        PART_TIME = "part_time", "Part time"
        CONTRACT = "contract", "Contract"
        INTERN = "intern", "Intern"

    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employee_profile",
    )

    class ProfileState(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        RETURNED = "returned", "Returned"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"

    profile_status = models.CharField(
        max_length=16, choices=ProfileState.choices, default=ProfileState.ACTIVE, editable=False
    )
    profile_note = models.TextField(blank=True, editable=False)
    profile_verified_at = models.DateTimeField(null=True, blank=True, editable=False)
    profile_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, related_name="+", on_delete=models.PROTECT, editable=False
    )
    employee_code = models.CharField(max_length=32)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    middle_name = models.CharField(max_length=100, blank=True)
    official_phone = models.CharField(max_length=20, blank=True)
    grade = models.ForeignKey("hrms.Grade", on_delete=models.PROTECT, null=True, blank=True)
    # Preserve legacy choices until HR approves the mapping for each tenant.
    employment_type_master = models.ForeignKey(
        "hrms.EmploymentType", db_column="employment_type_id", on_delete=models.PROTECT, null=True, blank=True
    )
    employee_status = models.ForeignKey("hrms.EmployeeStatus", on_delete=models.PROTECT, null=True, blank=True)
    confirmation_date = models.DateField(null=True, blank=True)
    notice_period_days = models.PositiveIntegerField(null=True, blank=True)
    contract_end_date = models.DateField(null=True, blank=True)

    work_email = models.EmailField(blank=True)
    personal_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    profile_photo = models.FileField(
        upload_to=employee_profile_photo_path,
        blank=True,
        null=True,
        max_length=255,
    )
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, blank=True)
    address = models.TextField(blank=True)
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=32, blank=True)

    company = models.ForeignKey("hrms.Company", on_delete=models.PROTECT, related_name="employees")
    branch = models.ForeignKey("hrms.Branch", null=True, blank=True, on_delete=models.PROTECT, related_name="employees")
    department = models.ForeignKey(
        "hrms.Department",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employees",
    )
    designation = models.ForeignKey(
        "hrms.Designation",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employees",
    )
    location = models.ForeignKey(
        "hrms.Location", null=True, blank=True, on_delete=models.SET_NULL, related_name="employees"
    )
    shift = models.ForeignKey("hrms.Shift", null=True, blank=True, on_delete=models.SET_NULL, related_name="employees")
    reports_to = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_reports"
    )

    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    date_of_joining = models.DateField()
    probation_end_date = models.DateField(null=True, blank=True)
    date_of_leaving = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["employee_code"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee_code"],
                condition=models.Q(is_deleted=False),
                name="uniq_employee_code_per_tenant",
            )
        ]

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.first_name, self.middle_name, self.last_name) if part).strip()

    def __str__(self) -> str:
        return f"{self.employee_code} - {self.full_name}"


def employee_document_path(instance, filename: str) -> str:
    return f"hrms/{instance.tenant_id}/employees/{instance.employee_id}/{uuid.uuid4().hex}_{filename}"


class EmployeeDocument(TenantOwnedModel):
    class DocType(models.TextChoices):
        ID_PROOF = "id_proof", "ID proof"
        ADDRESS_PROOF = "address_proof", "Address proof"
        OFFER_LETTER = "offer_letter", "Offer letter"
        CONTRACT = "contract", "Contract"
        CERTIFICATE = "certificate", "Certificate"
        OTHER = "other", "Other"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="documents")
    doc_type = models.CharField(max_length=20, choices=DocType.choices, default=DocType.OTHER)
    title = models.CharField(max_length=200)
    document_type = models.ForeignKey("hrms.DocumentType", on_delete=models.PROTECT, null=True, blank=True)
    document_number_ciphertext = models.TextField(blank=True, editable=False)
    version = models.PositiveIntegerField(default=1)
    issue_date = models.DateField(null=True, blank=True)
    issue_place = models.CharField(max_length=150, blank=True)
    issuing_country = models.CharField(max_length=100, blank=True)
    file_hash = models.CharField(max_length=64, blank=True)
    file_size = models.PositiveBigIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=150, blank=True)
    verification_status = models.CharField(max_length=20, default="pending")
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    file = models.FileField(upload_to=employee_document_path, max_length=255)
    expiry_date = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["-created_at"]


class BankDetail(TenantOwnedModel):
    """The legacy account_number column stays empty after migration."""

    class AccountType(models.TextChoices):
        SAVINGS = "savings", "Savings"
        CURRENT = "current", "Current"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="bank_details")
    account_holder_name = models.CharField(max_length=160)
    bank_name = models.CharField(max_length=120)
    account_number = models.CharField(max_length=34, blank=True, editable=False)
    ifsc_code = models.CharField(max_length=20)
    branch = models.CharField(max_length=120, blank=True)
    account_type = models.CharField(max_length=10, choices=AccountType.choices, default=AccountType.SAVINGS)

    account_number_ciphertext = models.TextField(blank=True, editable=False)
    account_number_last4 = models.CharField(max_length=4, blank=True, editable=False)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    verification_status = models.CharField(max_length=20, default="pending")
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "employee_bankdetail"
        constraints = [
            models.UniqueConstraint(
                fields=["employee"],
                condition=models.Q(is_primary=True, is_active=True),
                name="hr_one_primary_salary_bank",
            )
        ]
        ordering = ["employee__employee_code", "-is_primary", "-created_at"]
