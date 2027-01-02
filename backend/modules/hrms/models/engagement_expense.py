from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementExpense(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    event = models.ForeignKey("hrms.EngagementEvent", models.PROTECT, related_name="+")
    category = models.ForeignKey("hrms.EngagementExpenseCategory", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    vendor = models.CharField(max_length=180, blank=True)
    invoice = models.CharField(max_length=180, blank=True)
    incurred = models.DateField()
    billed = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    approved = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)
    payment = models.CharField(max_length=180, blank=True)
    paid = models.DateField(null=True)
    note = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_expense")]


class EngagementAttachment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    target = models.UUIDField()
    content = models.BinaryField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "target"], name="hr_eng_attachment")]
