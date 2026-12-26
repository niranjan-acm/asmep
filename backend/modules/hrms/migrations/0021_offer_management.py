"""Versioned recruitment offers and controlled CTC revisions."""

import uuid

from django.conf import settings
from django.db import migrations, models


def _record_fields():
    return [
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("updated_at", models.DateTimeField(auto_now=True)),
        ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
        ("is_deleted", models.BooleanField(default=False)),
        ("deleted_at", models.DateTimeField(null=True, blank=True)),
        ("created_by", models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="+")),
        ("updated_by", models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name="+")),
    ]


class Migration(migrations.Migration):
    dependencies = [
        ("hrms", "0020_ctc_proposal"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField("ctcproposal", "superseded_at", models.DateTimeField(null=True, blank=True)),
        migrations.RemoveConstraint("ctcproposal", "ctc_one_final_proposal"),
        migrations.AddConstraint(
            "ctcproposal",
            models.UniqueConstraint(
                fields=["tenant", "application"],
                condition=models.Q(finalized_at__isnull=False, superseded_at__isnull=True),
                name="ctc_current_final",
            ),
        ),
        migrations.CreateModel(
            name="OfferLetterConfiguration",
            fields=[
                *_record_fields(),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("prefix", models.CharField(max_length=24)),
                ("letterhead", models.TextField()),
                ("signatory", models.CharField(max_length=160)),
                ("validity", models.PositiveSmallIntegerField(default=7)),
                ("bonus", models.DecimalField(max_digits=12, decimal_places=2, default=0)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "company"], name="offerletterconfiguration_0")
                ]
            },
        ),
        migrations.CreateModel(
            name="OfferLetterSequence",
            fields=[
                *_record_fields(),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("year", models.PositiveIntegerField()),
                ("counter", models.PositiveIntegerField(default=0)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "company", "year"], name="offerlettersequence_0")
                ]
            },
        ),
        migrations.CreateModel(
            name="OfferLetter",
            fields=[
                *_record_fields(),
                ("application", models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="+")),
                ("proposal", models.ForeignKey("hrms.CTCProposal", models.PROTECT, related_name="+")),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("reference", models.CharField(max_length=100)),
                ("revision", models.PositiveIntegerField()),
                ("status", models.CharField(max_length=16, default="draft")),
                ("snapshot", models.JSONField()),
                ("offer_date", models.DateField()),
                ("deadline", models.DateField()),
                ("joining", models.DateField()),
                ("version", models.PositiveIntegerField(default=1)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "application", "revision"], name="offerletter_0"),
                    models.UniqueConstraint(fields=["tenant", "company", "reference"], name="offerletter_1"),
                ]
            },
        ),
        migrations.CreateModel(
            name="OfferLetterDocument",
            fields=[
                *_record_fields(),
                ("offer", models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")),
                ("kind", models.CharField(max_length=10)),
                ("content", models.BinaryField()),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "offer", "kind"], name="offerletterdocument_0")
                ]
            },
        ),
        migrations.CreateModel(
            name="OfferLetterHistory",
            fields=[
                *_record_fields(),
                ("offer", models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")),
                ("event", models.CharField(max_length=30)),
                ("reason", models.TextField(blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="OfferVerification",
            fields=[
                *_record_fields(),
                ("offer", models.ForeignKey("hrms.OfferLetter", models.PROTECT, related_name="+")),
                ("background", models.BooleanField()),
                ("references", models.BooleanField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "offer"], name="offerverification_0")]},
        ),
    ]
