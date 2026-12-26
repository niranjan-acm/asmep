"""Store application-specific CTC snapshots."""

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
        ("hrms", "0019_ctc_configuration"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CTCProposal",
            fields=[
                *_record_fields(),
                ("application", models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="ctc_proposals")),
                ("configuration", models.ForeignKey("hrms.CTCConfiguration", models.PROTECT, related_name="proposals")),
                ("revision", models.PositiveIntegerField()),
                ("snapshot", models.JSONField()),
                ("finalized_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "ordering": ["-revision"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=["tenant", "application", "revision"], name="ctc_proposal_revision"
                    ),
                    models.UniqueConstraint(
                        fields=["tenant", "application"],
                        condition=models.Q(finalized_at__isnull=False),
                        name="ctc_one_final_proposal",
                    ),
                ],
            },
        ),
    ]
