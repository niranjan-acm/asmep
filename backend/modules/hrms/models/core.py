from datetime import time

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from kernel.common.models import MasterRecord, TenantOwnedModel


def default_weekly_off() -> list[int]:
    return [6]  # Sunday. Monday=0 ... Sunday=6


class Company(MasterRecord):
    """A legal entity. One tenant (customer) can own several companies."""

    name = models.CharField(max_length=200)
    company_code = models.CharField(max_length=20, blank=True, null=True)
    cin = models.CharField(max_length=21, blank=True)
    gstin = models.CharField(max_length=15, blank=True)
    pan = models.CharField(max_length=10, blank=True)
    tan = models.CharField(max_length=10, blank=True)
    website = models.URLField(max_length=255, blank=True)
    logo = models.CharField(max_length=500, blank=True)
    incorporation_date = models.DateField(blank=True, null=True)
    legal_name = models.CharField(max_length=200, blank=True)
    registration_number = models.CharField(max_length=64, blank=True)
    tax_id = models.CharField(max_length=64, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    country = models.CharField(max_length=2, default="IN")
    currency = models.CharField(max_length=3, default="INR")
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    weekly_off_days = models.JSONField(default=default_weekly_off)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_company_name_per_tenant"),
            models.UniqueConstraint(
                models.functions.Upper("company_code"), "tenant", name="uniq_company_code_per_tenant"
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Department(MasterRecord):
    description = models.TextField(blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="departments")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    head = models.ForeignKey("hrms.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "code"], name="uniq_department_code_per_company")
        ]

    def __str__(self) -> str:
        return self.name


class Designation(MasterRecord):
    company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    designation_code = models.CharField(max_length=20, null=True, blank=True)
    description = models.TextField(blank=True)
    name = models.CharField(max_length=120)
    level = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["level", "name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_designation_per_tenant"),
            models.UniqueConstraint(
                models.functions.Upper("designation_code"), "tenant", "company", name="unique_designation_code"
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Location(MasterRecord):
    branch = models.ForeignKey("hrms.Branch", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    project_id = models.UUIDField(blank=True, null=True)
    location_code = models.CharField(max_length=20, null=True, blank=True)
    location_type = models.CharField(
        max_length=30, choices=[("office", "Office"), ("site", "Site"), ("client", "Client")], default="office"
    )
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    geofence_radius = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    geofence_enabled = models.BooleanField(default=False)
    timezone = models.CharField(max_length=50, default="Asia/Kolkata")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="locations")
    name = models.CharField(max_length=150)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    country = models.CharField(max_length=2, default="IN")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "name"], name="uniq_location_per_company"),
            models.UniqueConstraint(
                models.functions.Upper("location_code"), "tenant", "company", name="unique_location_code"
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Shift(TenantOwnedModel):
    name = models.CharField(max_length=80)
    start_time = models.TimeField(default=time(9, 0))
    end_time = models.TimeField(default=time(18, 0))
    grace_minutes = models.PositiveSmallIntegerField(default=10)
    full_day_minutes = models.PositiveSmallIntegerField(default=480)
    half_day_minutes = models.PositiveSmallIntegerField(default=240)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "name"], name="uniq_shift_name_per_tenant")]

    def __str__(self) -> str:
        return self.name


class Branch(MasterRecord):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    branch_code = models.CharField(max_length=20)
    branch_name = models.CharField(max_length=150)

    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="IN")
    postal_code = models.CharField(max_length=10, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    branch_head = models.ForeignKey("hrms.Employee", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    is_head_office = models.BooleanField(default=False)

    class Meta:
        db_table = "branch_master"
        ordering = ["branch_name", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Upper("branch_code"), "tenant", "company", name="unique_branch_code"
            ),
            models.UniqueConstraint(
                fields=["tenant", "company"],
                condition=models.Q(is_head_office=True, is_active=True),
                name="one_active_head_office",
            ),
        ]

    def __str__(self):
        return self.branch_name


class Grade(MasterRecord):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    grade_code = models.CharField(max_length=20)
    grade_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    grade_level = models.PositiveIntegerField()

    class Meta:
        db_table = "grade_master"
        ordering = ["grade_name", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Upper("grade_code"), "tenant", "company", name="unique_grade_code"
            ),
        ]

    def __str__(self):
        return self.grade_name


class EmploymentType(MasterRecord):
    type_code = models.CharField(max_length=20)
    type_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "employment_type_master"
        ordering = ["type_name", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Upper("type_code"), "tenant", name="unique_type_code"),
        ]

    def __str__(self):
        return self.type_name


class EmployeeStatus(MasterRecord):
    status_code = models.CharField(max_length=20)
    status_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_terminal = models.BooleanField(default=False)

    class Meta:
        db_table = "employee_status_master"
        ordering = ["status_name", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Upper("status_code"), "tenant", name="unique_status_code"),
        ]

    def __str__(self):
        return self.status_name


class DocumentType(MasterRecord):
    document_code = models.CharField(max_length=30)
    document_name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50)
    is_mandatory = models.BooleanField(default=False)
    requires_verification = models.BooleanField(default=False)
    requires_expiry_date = models.BooleanField(default=False)
    allowed_file_types = models.JSONField(default=list, blank=True)
    max_file_size_mb = models.PositiveIntegerField(default=5, validators=[MinValueValidator(1)])

    class Meta:
        db_table = "document_type_master"
        ordering = ["document_name", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Upper("document_code"), "tenant", name="unique_document_code"),
        ]

    def __str__(self):
        return self.document_name


class Relationship(MasterRecord):
    relationship_code = models.CharField(max_length=20)
    relationship_name = models.CharField(max_length=50)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "relationship_master"
        ordering = ["relationship_name", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Upper("relationship_code"), "tenant", name="unique_relationship_code"
            ),
        ]

    def __str__(self):
        return self.relationship_name


class Qualification(MasterRecord):
    qualification_code = models.CharField(max_length=20)
    qualification_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    qualification_level = models.CharField(max_length=50)

    class Meta:
        db_table = "qualification_master"
        ordering = ["qualification_name", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Upper("qualification_code"), "tenant", name="unique_qualification_code"
            ),
        ]

    def __str__(self):
        return self.qualification_name


class RecruitmentSource(MasterRecord):
    source_code = models.CharField(max_length=20)
    source_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "recruitment_source_master"
        ordering = ["source_name", "pk"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Upper("source_code"), "tenant", name="unique_recruitment_source_code"
            ),
        ]

    def __str__(self):
        return self.source_name


class InterviewType(MasterRecord):
    type_code = models.CharField(max_length=20)
    type_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "interview_type_master"
        ordering = ["type_name", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Upper("type_code"), "tenant", name="unique_interview_type_code"),
        ]

    def __str__(self):
        return self.type_name


class Skill(MasterRecord):
    skill_code = models.CharField(max_length=20)
    skill_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    skill_category = models.CharField(max_length=100)

    class Meta:
        db_table = "skill_master"
        ordering = ["skill_name", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Upper("skill_code"), "tenant", name="unique_skill_code"),
        ]

    def __str__(self):
        return self.skill_name
