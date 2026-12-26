from django.db import models

from .ctc import _CTCRecord


class OfferLetterConfiguration(_CTCRecord):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    prefix = models.CharField(max_length=24)
    letterhead = models.TextField()
    signatory = models.CharField(max_length=160)
    validity = models.PositiveSmallIntegerField(default=7)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company"], name="offerletterconfiguration_0")]


class OfferLetterSequence(_CTCRecord):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    year = models.PositiveIntegerField()
    counter = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "year"], name="offerlettersequence_0")]


class OfferLetter(_CTCRecord):
    application = models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="+")
    proposal = models.ForeignKey("hrms.CTCProposal", models.PROTECT, related_name="+")
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    reference = models.CharField(max_length=100)
    revision = models.PositiveIntegerField()
    status = models.CharField(max_length=16, default="draft")
    snapshot = models.JSONField()
    offer_date = models.DateField()
    deadline = models.DateField()
    joining = models.DateField()
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "application", "revision"], name="offerletter_0"),
            models.UniqueConstraint(fields=["tenant", "company", "reference"], name="offerletter_1"),
        ]


class OfferLetterDocument(_CTCRecord):
    offer = models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=10)
    content = models.BinaryField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "offer", "kind"], name="offerletterdocument_0")]


class OfferLetterHistory(_CTCRecord):
    offer = models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")
    event = models.CharField(max_length=30)
    reason = models.TextField(blank=True)


class OfferVerification(_CTCRecord):
    offer = models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")
    background = models.BooleanField()
    references = models.BooleanField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "offer"], name="offerverification_0")]
