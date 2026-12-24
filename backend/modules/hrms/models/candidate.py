from django.db import models

from kernel.common.models import TenantOwnedModel


class Candidate(TenantOwnedModel):
    first_name = models.CharField(max_length=80)
    middle_name = models.CharField(max_length=80, blank=True)
    last_name = models.CharField(max_length=80, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=25, blank=True)
    alternate_phone = models.CharField(max_length=25, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=400, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pin_code = models.CharField(max_length=12, blank=True)
    experience_years = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    current_company = models.CharField(max_length=160, blank=True)
    designation = models.CharField(max_length=160, blank=True)
    current_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    expected_ctc = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notice_days = models.PositiveSmallIntegerField(null=True, blank=True)
    available_on = models.DateField(null=True, blank=True)
    source = models.ForeignKey("hrms.RecruitmentSource", models.PROTECT, related_name="+", null=True, blank=True)
    reference = models.CharField(max_length=160, blank=True)
    remarks = models.TextField(blank=True)
    revision = models.PositiveIntegerField(default=1)
    submitted = models.BooleanField(default=False)
    draft_job = models.ForeignKey("hrms.JobPosting", models.PROTECT, related_name="+", null=True, blank=True)


class CandidateQualification(TenantOwnedModel):
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="education")
    revision = models.PositiveIntegerField(default=1)
    qualification = models.ForeignKey("hrms.Qualification", models.PROTECT, related_name="+")
    institute = models.CharField(max_length=160, blank=True)
    passing_year = models.PositiveSmallIntegerField(null=True, blank=True)


class CandidateExperience(TenantOwnedModel):
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="experience")
    revision = models.PositiveIntegerField(default=1)
    employer = models.CharField(max_length=160)
    position = models.CharField(max_length=160, blank=True)
    started_on = models.DateField(null=True, blank=True)
    ended_on = models.DateField(null=True, blank=True)


class CandidateSkill(TenantOwnedModel):
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="skills")
    revision = models.PositiveIntegerField(default=1)
    skill = models.ForeignKey("hrms.Skill", models.PROTECT, related_name="+")


class CandidateLanguage(TenantOwnedModel):
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="languages")
    revision = models.PositiveIntegerField(default=1)
    language = models.ForeignKey("hrms.Language", models.PROTECT, related_name="+")


class CandidateResume(TenantOwnedModel):
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="resumes")
    version = models.PositiveIntegerField()
    extension = models.CharField(max_length=4)
    content = models.BinaryField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "candidate", "version"], name="uniq_candidate_resume"),
        ]
