from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementAnnouncement(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    start = models.DateField()
    end = models.DateField()
    scope = models.CharField(max_length=180, blank=True)
    value = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=180, blank=True)
    author = models.UUIDField()


class EngagementAnnouncementReceipt(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    announcement = models.ForeignKey("hrms.EngagementAnnouncement", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "company", "announcement", "employee"], name="hr_eng_announcementreceipt"
            )
        ]


class EngagementPrivacyPreference(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    birthday = models.BooleanField(default=False)
    anniversary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "employee"], name="hr_eng_privacypreference")
        ]
