"""Employee profile sections shared by manual entry and future imports."""

from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from kernel.common.models import MasterRecord


class Language(MasterRecord):
    language_code = models.CharField(max_length=20)
    language_name = models.CharField(max_length=100)

    class Meta:
        db_table = "language_master"
        constraints = [
            models.UniqueConstraint(models.functions.Upper("language_code"), "tenant", name="hr_language_code")
        ]


class EmployeeSection(MasterRecord):
    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="+")
    # Stable reference supplied for repeatable rows by the import service.
    source_ref = models.CharField(max_length=100, blank=True)

    class Meta:
        abstract = True
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "source_ref"],
                condition=~models.Q(source_ref=""),
                name="%(class)s_source_ref",
            )
        ]


class EmployeePersonalDetails(MasterRecord):
    employee = models.OneToOneField("hrms.Employee", on_delete=models.PROTECT, related_name="personal_details")
    nationality = models.CharField(max_length=100, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    marital_status = models.CharField(max_length=30, blank=True)
    wedding_anniversary = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "employee_personal_details"


class EmployeeAddress(EmployeeSection):
    address_type = models.CharField(max_length=12, choices=[("present", "Present"), ("permanent", "Permanent")])
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    telephone = models.CharField(max_length=32, blank=True)
    mobile = models.CharField(max_length=32, blank=True)
    personal_email = models.EmailField(blank=True)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_address"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.UniqueConstraint(
                fields=["employee", "address_type"], condition=models.Q(is_active=True), name="hr_address_active_type"
            ),
        ]


class EmployeeEmergencyContact(EmployeeSection):
    contact_name = models.CharField(max_length=150)
    mobile = models.CharField(max_length=32)
    address = models.TextField(blank=True)
    relationship = models.ForeignKey("hrms.Relationship", on_delete=models.PROTECT, blank=True, null=True)
    is_primary = models.BooleanField(default=False)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_emergency_contact"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.UniqueConstraint(
                fields=["employee"],
                condition=models.Q(is_active=True, is_primary=True),
                name="hr_primary_emergency_contact",
            ),
        ]


class EmployeeFamilyDetails(EmployeeSection):
    relationship = models.ForeignKey("hrms.Relationship", on_delete=models.PROTECT)
    full_name = models.CharField(max_length=200)
    occupation = models.CharField(max_length=150, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    is_dependent = models.BooleanField(default=False)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_family_details"


class EmployeeNominee(EmployeeSection):
    relationship = models.ForeignKey("hrms.Relationship", on_delete=models.PROTECT)
    scheme_code = models.CharField(max_length=30)
    nominee_name_ciphertext = models.TextField(editable=False)
    guardian_details_ciphertext = models.TextField(blank=True, editable=False)
    date_of_birth = models.DateField(null=True, blank=True)
    share_percent = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(100)]
    )
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    verification_status = models.CharField(max_length=20, default="pending", editable=False)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_nominee"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.CheckConstraint(
                condition=models.Q(share_percent__gt=0, share_percent__lte=100), name="hr_nominee_share_range"
            ),
        ]


class EmployeeQualification(EmployeeSection):
    qualification = models.ForeignKey("hrms.Qualification", on_delete=models.PROTECT)
    specialization = models.CharField(max_length=150, blank=True)
    institute_name = models.CharField(max_length=200)
    institute_location = models.CharField(max_length=150, blank=True)
    from_year = models.PositiveSmallIntegerField(null=True, blank=True)
    to_year = models.PositiveSmallIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=30, blank=True)
    percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    is_highest_qualification = models.BooleanField(default=False)
    document = models.ForeignKey("hrms.EmployeeDocument", on_delete=models.PROTECT, null=True, blank=True)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_qualification"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.UniqueConstraint(
                fields=["employee"],
                condition=models.Q(is_highest_qualification=True, is_active=True),
                name="hr_one_highest_qualification",
            ),
        ]


class EmployeeTraining(EmployeeSection):
    organization = models.CharField(max_length=200)
    program = models.CharField(max_length=200)
    location = models.CharField(max_length=150, blank=True)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    conducted_by = models.CharField(max_length=150, blank=True)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_training"


class EmployeeExperience(EmployeeSection):
    organization_name = models.CharField(max_length=200)
    location = models.CharField(max_length=150, blank=True)
    designation = models.CharField(max_length=150)
    annual_ctc = models.DecimalField(
        max_digits=16, decimal_places=2, blank=True, null=True, validators=[MinValueValidator(0)]
    )
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)
    reason_for_leaving = models.TextField(blank=True)
    experience_document = models.ForeignKey(
        "hrms.EmployeeDocument", on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )
    relieving_document = models.ForeignKey(
        "hrms.EmployeeDocument", on_delete=models.PROTECT, related_name="+", null=True, blank=True
    )

    class Meta(EmployeeSection.Meta):
        db_table = "employee_experience"


class EmployeeSkill(EmployeeSection):
    skill = models.ForeignKey("hrms.Skill", on_delete=models.PROTECT)
    proficiency_level = models.CharField(max_length=50, blank=True)
    experience_years = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    is_primary = models.BooleanField(default=False)
    remarks = models.TextField(blank=True)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_skill"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.UniqueConstraint(fields=["employee", "skill"], name="hr_employee_skill"),
        ]


class EmployeeLanguage(EmployeeSection):
    language = models.ForeignKey(Language, on_delete=models.PROTECT)
    can_read = models.BooleanField(default=False)
    can_write = models.BooleanField(default=False)
    can_speak = models.BooleanField(default=False)

    class Meta(EmployeeSection.Meta):
        db_table = "employee_language"
        constraints = [
            *EmployeeSection.Meta.constraints,
            models.UniqueConstraint(fields=["employee", "language"], name="hr_employee_language"),
        ]
