from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementSurvey(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    start = models.DateField()
    end = models.DateField()
    scope = models.CharField(max_length=180, blank=True)
    value = models.CharField(max_length=180, blank=True)
    anonymous = models.BooleanField(default=False)
    status = models.CharField(max_length=180, blank=True)


class EngagementSurveyQuestion(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    survey = models.ForeignKey("hrms.EngagementSurvey", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    kind = models.CharField(max_length=180, blank=True)
    options = models.JSONField(default=list)


class EngagementSurveyResponse(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    survey = models.ForeignKey("hrms.EngagementSurvey", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    answers = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "survey", "employee"], name="hr_eng_surveyresponse")
        ]


class EngagementSuggestion(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    status = models.CharField(max_length=180, blank=True)
    response = models.TextField(blank=True)
