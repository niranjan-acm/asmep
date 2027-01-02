from django.db import models

from kernel.common.models import TenantOwnedModel


class ExitAttachment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    target = models.UUIDField()
    content = models.BinaryField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "target"], name="hr_x_18")]


class ExitDocument(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=180, blank=True)
    version = models.PositiveIntegerField(default=0)
    template = models.ForeignKey("hrms.ExitDocumentTemplate", models.PROTECT, related_name="+")
    content = models.BinaryField()
    status = models.CharField(max_length=180, blank=True)
    author = models.UUIDField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "case", "kind", "version"], name="hr_x_19")]
