from django.db import models

from kernel.common.models import TenantOwnedModel


class JobPosting(TenantOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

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
        ordering = ["-created_at"]


def resume_path(instance, filename: str) -> str:
    return f"hrms/{instance.tenant_id}/recruitment/{instance.job_id}/{filename}"


class Applicant(TenantOwnedModel):
    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SCREENING = "screening", "Screening"
        INTERVIEW = "interview", "Interview"
        OFFERED = "offered", "Offered"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"

    job = models.ForeignKey(JobPosting, on_delete=models.PROTECT, related_name="applicants")
    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True)
    resume = models.FileField(upload_to=resume_path, max_length=255, null=True, blank=True)
    source = models.CharField(max_length=60, blank=True)
    expected_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.APPLIED)
    notes = models.TextField(blank=True)
    employee = models.OneToOneField("hrms.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["tenant", "job", "email"], name="uniq_applicant_per_job")]
