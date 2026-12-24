import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0016_vacancy_management")]

    operations = [
        migrations.CreateModel(
            name="Candidate",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("first_name", models.CharField(max_length=80)),
                ("middle_name", models.CharField(max_length=80, blank=True)),
                ("last_name", models.CharField(max_length=80, blank=True)),
                ("email", models.EmailField(blank=True)),
                ("phone", models.CharField(max_length=25, blank=True)),
                ("alternate_phone", models.CharField(max_length=25, blank=True)),
                ("birth_date", models.DateField(null=True, blank=True)),
                ("gender", models.CharField(max_length=30, blank=True)),
                ("address", models.CharField(max_length=400, blank=True)),
                ("city", models.CharField(max_length=100, blank=True)),
                ("state", models.CharField(max_length=100, blank=True)),
                ("pin_code", models.CharField(max_length=12, blank=True)),
                ("experience_years", models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)),
                ("current_company", models.CharField(max_length=160, blank=True)),
                ("designation", models.CharField(max_length=160, blank=True)),
                ("current_ctc", models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)),
                ("expected_ctc", models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)),
                ("notice_days", models.PositiveSmallIntegerField(null=True, blank=True)),
                ("available_on", models.DateField(null=True, blank=True)),
                ("source", models.ForeignKey("hrms.RecruitmentSource", models.PROTECT, related_name="+", null=True, blank=True)),
                ("reference", models.CharField(max_length=160, blank=True)),
                ("remarks", models.TextField(blank=True)),
                ("revision", models.PositiveIntegerField(default=1)),
                ("submitted", models.BooleanField(default=False)),
                ("draft_job", models.ForeignKey("hrms.JobPosting", models.PROTECT, related_name="+", null=True, blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="CandidateQualification",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="education")),
                ("revision", models.PositiveIntegerField(default=1)),
                ("qualification", models.ForeignKey("hrms.Qualification", models.PROTECT, related_name="+")),
                ("institute", models.CharField(max_length=160, blank=True)),
                ("passing_year", models.PositiveSmallIntegerField(null=True, blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="CandidateExperience",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="experience")),
                ("revision", models.PositiveIntegerField(default=1)),
                ("employer", models.CharField(max_length=160)),
                ("position", models.CharField(max_length=160, blank=True)),
                ("started_on", models.DateField(null=True, blank=True)),
                ("ended_on", models.DateField(null=True, blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="CandidateSkill",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="skills")),
                ("revision", models.PositiveIntegerField(default=1)),
                ("skill", models.ForeignKey("hrms.Skill", models.PROTECT, related_name="+")),
            ],
        ),
        migrations.CreateModel(
            name="CandidateLanguage",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="languages")),
                ("revision", models.PositiveIntegerField(default=1)),
                ("language", models.ForeignKey("hrms.Language", models.PROTECT, related_name="+")),
            ],
        ),
        migrations.CreateModel(
            name="CandidateResume",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("candidate", models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="resumes")),
                ("version", models.PositiveIntegerField()),
                ("extension", models.CharField(max_length=4)),
                ("content", models.BinaryField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "candidate", "version"], name="uniq_candidate_resume")]},
        ),
        migrations.AddField(model_name="applicant", name="candidate", field=models.ForeignKey("hrms.Candidate", models.PROTECT, related_name="applications", null=True, blank=True)),
        migrations.AddField(model_name="applicant", name="resume_version", field=models.ForeignKey("hrms.CandidateResume", models.PROTECT, related_name="+", null=True, blank=True)),
        migrations.AddConstraint(model_name="applicant", constraint=models.UniqueConstraint(fields=["tenant", "job", "candidate"], name="uniq_candidate_application")),
    ]
