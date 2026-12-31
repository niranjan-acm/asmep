from django.db import models

from kernel.common.models import TenantOwnedModel


class JobPosting(TenantOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    class Visibility(models.TextChoices):
        INTERNAL = "internal", "Internal"
        EXTERNAL = "external", "External"
        BOTH = "both", "Both"

    vacancy_code = models.CharField(max_length=32, null=True, blank=True, editable=False)
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.INTERNAL)
    responsibilities = models.TextField(blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    company = models.ForeignKey("hrms.Company", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    branch = models.ForeignKey("hrms.Branch", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    grade = models.ForeignKey("hrms.Grade", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    qualification = models.ForeignKey(
        "hrms.Qualification", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    employment_type_master = models.ForeignKey(
        "hrms.EmploymentType", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    min_experience = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    max_experience = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    min_annual_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    max_annual_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    title = models.CharField(max_length=200)
    department = models.ForeignKey(
        "hrms.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    designation = models.ForeignKey(
        "hrms.Designation", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    location = models.ForeignKey("hrms.Location", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    hiring_manager = models.ForeignKey(
        "hrms.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    employment_type = models.CharField(max_length=20, default="full_time")
    openings = models.PositiveSmallIntegerField(default=1)
    description = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    opened_at = models.DateTimeField(null=True, blank=True)
    closes_on = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "vacancy_code"], name="unique_vacancy_code_per_tenant"),
        ]
        ordering = ["-created_at"]


class VacancySkill(TenantOwnedModel):
    vacancy = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="skill_links")
    skill = models.ForeignKey("hrms.Skill", on_delete=models.PROTECT, related_name="+")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "vacancy", "skill"], name="unique_vacancy_skill"),
        ]


def resume_path(instance, filename: str) -> str:
    return f"hrms/{instance.tenant_id}/recruitment/{instance.job_id}/{filename}"


class Applicant(TenantOwnedModel):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SCREENING = "screening", "Screening"
        SHORTLISTED = "shortlisted", "Shortlisted"
        HOLD = "hold", "On hold"
        SELECTED = "selected", "Selected"
        WITHDRAWN = "withdrawn", "Withdrawn"
        INTERVIEW = "interview", "Interview"
        OFFERED = "offered", "Offered"
        ONBOARDING = "onboarding", "Pre-Onboarding"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"

    job = models.ForeignKey(JobPosting, on_delete=models.PROTECT, related_name="applicants")
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="applications", null=True, blank=True)
    resume_version = models.ForeignKey("hrms.CandidateResume", models.PROTECT, related_name="+", null=True, blank=True)
    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True)
    resume = models.FileField(upload_to=resume_path, max_length=255, null=True, blank=True)
    source = models.CharField(max_length=60, blank=True)
    expected_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    held_from = models.CharField(max_length=12, blank=True)
    notes = models.TextField(blank=True)
    employee = models.OneToOneField("hrms.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "job", "email"], name="uniq_applicant_per_job"),
            models.UniqueConstraint(fields=["tenant", "job", "candidate"], name="uniq_candidate_application"),
        ]
