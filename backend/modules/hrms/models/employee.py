import uuid

from django.conf import settings
from django.db import models

from kernel.common.models import SoftDeleteModel, TenantOwnedModel


def employee_profile_photo_path(instance, filename: str) -> str:
    return f"hrms/{instance.tenant_id}/employees/{instance.id}/profile-photo/{uuid.uuid4().hex}_{filename}"


class Employee(TenantOwnedModel, SoftDeleteModel):
    class Status(models.TextChoices):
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
    employee_code = models.CharField(max_length=32)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80, blank=True)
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
        return f"{self.first_name} {self.last_name}".strip()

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
    file = models.FileField(upload_to=employee_document_path, max_length=255)
    expiry_date = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["-created_at"]


class BankDetail(TenantOwnedModel):
    """Sensitive. Visible only to HR/Admin and the employee. Encrypt at rest in production."""

    class AccountType(models.TextChoices):
        SAVINGS = "savings", "Savings"
        CURRENT = "current", "Current"

    employee = models.OneToOneField(Employee, on_delete=models.PROTECT, related_name="bank_detail")
    account_holder_name = models.CharField(max_length=160)
    bank_name = models.CharField(max_length=120)
    account_number = models.CharField(max_length=34)
    ifsc_code = models.CharField(max_length=20)
    branch = models.CharField(max_length=120, blank=True)
    account_type = models.CharField(max_length=10, choices=AccountType.choices, default=AccountType.SAVINGS)

    class Meta:
        ordering = ["employee__employee_code"]
