import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0017_candidate_management")]

    operations = [
        migrations.AddField(
            model_name="applicant", name="held_from", field=models.CharField(max_length=12, blank=True)
        ),
        migrations.AlterField(
            model_name="applicant",
            name="status",
            field=models.CharField(
                max_length=12,
                default="applied",
                choices=[
                    ("applied", "Applied"),
                    ("screening", "Screening"),
                    ("shortlisted", "Shortlisted"),
                    ("hold", "On hold"),
                    ("selected", "Selected"),
                    ("withdrawn", "Withdrawn"),
                    ("interview", "Interview"),
                    ("offered", "Offered"),
                    ("hired", "Hired"),
                    ("rejected", "Rejected"),
                ],
            ),
        ),
        migrations.CreateModel(
            name="ApplicationHistory",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("application", models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="history")),
                ("actor_id", models.UUIDField()),
                ("event", models.CharField(max_length=40)),
                ("stage", models.CharField(max_length=12)),
                ("reason", models.TextField(blank=True)),
            ],
        ),
        migrations.CreateModel(
            name="InterviewRound",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("application", models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="rounds")),
                ("number", models.PositiveIntegerField()),
                ("kind", models.ForeignKey("hrms.InterviewType", models.PROTECT, related_name="+")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "application", "number"], name="uniq_interviewround")]},
        ),
        migrations.CreateModel(
            name="InterviewSchedule",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("round", models.ForeignKey("hrms.InterviewRound", models.PROTECT, related_name="schedules")),
                ("revision", models.PositiveIntegerField()),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("mode", models.CharField(max_length=12)),
                ("venue", models.CharField(max_length=500)),
                ("coordinator", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("instructions", models.TextField(blank=True)),
                ("status", models.CharField(max_length=15, default="scheduled")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "round", "revision"], name="uniq_interviewschedule")]},
        ),
        migrations.CreateModel(
            name="InterviewPanel",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("schedule", models.ForeignKey("hrms.InterviewSchedule", models.PROTECT, related_name="panel")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "schedule", "employee"], name="uniq_interviewpanel")]},
        ),
        migrations.CreateModel(
            name="InterviewFeedback",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("member", models.OneToOneField("hrms.InterviewPanel", models.PROTECT, related_name="feedback")),
                ("technical", models.PositiveSmallIntegerField()),
                ("communication", models.PositiveSmallIntegerField()),
                ("experience", models.PositiveSmallIntegerField()),
                ("problem_solving", models.PositiveSmallIntegerField()),
                ("overall", models.PositiveSmallIntegerField()),
                ("recommendation", models.CharField(max_length=12)),
                ("remarks", models.TextField()),
            ],
        ),
        migrations.CreateModel(
            name="InterviewInvitation",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("schedule", models.ForeignKey("hrms.InterviewSchedule", models.PROTECT, related_name="invitations")),
                ("attempt", models.PositiveIntegerField()),
                ("status", models.CharField(max_length=15, default="pending")),
                ("message", models.TextField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant", "schedule", "attempt"], name="uniq_interviewinvitation")]},
        ),
    ]
