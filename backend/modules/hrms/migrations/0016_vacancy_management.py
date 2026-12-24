"""Extend job postings without assigning companies to historical vacancies."""

import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0015_recruitment_masters")]

    operations = [
        migrations.AddField(
            model_name="jobposting",
            name="vacancy_code",
            field=models.CharField(max_length=32, null=True, blank=True, editable=False),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="visibility",
            field=models.CharField(
                max_length=10,
                choices=[("internal", "Internal"), ("external", "External"), ("both", "Both")],
                default="internal",
            ),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="responsibilities",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="closed_at",
            field=models.DateTimeField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="company",
            field=models.ForeignKey("hrms.Company", null=True, blank=True, on_delete=models.PROTECT, related_name="+"),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="branch",
            field=models.ForeignKey("hrms.Branch", null=True, blank=True, on_delete=models.PROTECT, related_name="+"),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="grade",
            field=models.ForeignKey("hrms.Grade", null=True, blank=True, on_delete=models.PROTECT, related_name="+"),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="qualification",
            field=models.ForeignKey(
                "hrms.Qualification", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
            ),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="employment_type_master",
            field=models.ForeignKey(
                "hrms.EmploymentType", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
            ),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="min_experience",
            field=models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="max_experience",
            field=models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="min_annual_ctc",
            field=models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True),
        ),
        migrations.AddField(
            model_name="jobposting",
            name="max_annual_ctc",
            field=models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True),
        ),
        migrations.AddConstraint(
            model_name="jobposting",
            constraint=models.UniqueConstraint(
                fields=["tenant", "vacancy_code"], name="unique_vacancy_code_per_tenant"
            ),
        ),
        migrations.CreateModel(
            name="VacancySkill",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("is_active", models.BooleanField(default=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("skill", models.ForeignKey("hrms.Skill", on_delete=models.PROTECT, related_name="+")),
                ("vacancy", models.ForeignKey("hrms.JobPosting", on_delete=models.CASCADE, related_name="skill_links")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "vacancy", "skill"], name="unique_vacancy_skill"),
                ],
            },
        ),
    ]
