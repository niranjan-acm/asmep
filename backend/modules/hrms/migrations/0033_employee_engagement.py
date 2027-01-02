from django.db import migrations, models


class CreateEngagementModel(migrations.CreateModel):
    """Clone tenant and timestamp fields from the preceding historical state."""

    def state_forwards(self, app_label, state):
        source = state.models[app_label, "payslip"]
        inherited = ("id", "tenant", "created_at", "updated_at")
        fields = [(key, source.fields[key].clone()) for key in inherited]
        operation = migrations.CreateModel(self.name, fields + self.fields, options=self.options)
        operation.state_forwards(app_label, state)


class Migration(migrations.Migration):
    dependencies = [("hrms", "0032_policy_compliance")]
    operations = [
        CreateEngagementModel(
            name="EngagementCategory",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_category")]},
        ),
        CreateEngagementModel(
            name="EngagementEventType",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_eventtype")]},
        ),
        CreateEngagementModel(
            name="EngagementExpenseCategory",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_expensecategory")]},
        ),
        CreateEngagementModel(
            name="EngagementRewardType",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_rewardtype")]},
        ),
        CreateEngagementModel(
            name="EngagementPolicy",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
                ("ceiling", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("month", models.PositiveIntegerField(default=0)),
                ("minimum", models.PositiveIntegerField(default=0)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_policy")]},
        ),
        CreateEngagementModel(
            name="EngagementBudget",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("start", models.DateField()),
                ("version", models.PositiveIntegerField(default=0)),
                ("root", models.UUIDField()),
                ("author", models.UUIDField()),
                ("policy", models.ForeignKey("hrms.EngagementPolicy", models.PROTECT, related_name="+")),
                ("headcount", models.PositiveIntegerField(default=0)),
                ("payroll", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("rate", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("reserve", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("base", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("approver", models.UUIDField(null=True)),
                ("approved_at", models.DateTimeField(null=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","root","version"], name="hr_eng_budget")]},
        ),
        CreateEngagementModel(
            name="EngagementBudgetLine",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("budget", models.ForeignKey("hrms.EngagementBudget", models.PROTECT, related_name="+")),
                ("category", models.ForeignKey("hrms.EngagementCategory", models.PROTECT, related_name="+")),
                ("key", models.UUIDField()),
                ("title", models.CharField(max_length=180, blank=True)),
                ("basis", models.CharField(max_length=180, blank=True)),
                ("quantity", models.PositiveIntegerField(default=0)),
                ("price", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("frequency", models.PositiveIntegerField(default=0)),
                ("amount", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("note", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","budget","key"], name="hr_eng_budgetline")]},
        ),
        CreateEngagementModel(
            name="EngagementBudgetPhasing",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("line", models.ForeignKey("hrms.EngagementBudgetLine", models.PROTECT, related_name="+")),
                ("month", models.DateField()),
                ("amount", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","line","month"], name="hr_eng_budgetphasing")]},
        ),
        CreateEngagementModel(
            name="EngagementApprovalHistory",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("target", models.UUIDField()),
                ("actor", models.UUIDField()),
                ("action", models.CharField(max_length=180, blank=True)),
                ("note", models.TextField(blank=True)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementEvent",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("line", models.ForeignKey("hrms.EngagementBudgetLine", models.PROTECT, related_name="+")),
                ("kind", models.ForeignKey("hrms.EngagementEventType", models.PROTECT, related_name="+")),
                ("festival", models.BooleanField(default=False)),
                ("start", models.DateTimeField()),
                ("end", models.DateTimeField()),
                ("deadline", models.DateTimeField()),
                ("venue", models.CharField(max_length=180, blank=True)),
                ("organizer", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("capacity", models.PositiveIntegerField(default=0)),
                ("estimate", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("scope", models.CharField(max_length=180, blank=True)),
                ("value", models.CharField(max_length=180, blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("author", models.UUIDField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_event")]},
        ),
        CreateEngagementModel(
            name="EngagementEventParticipant",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("event", models.ForeignKey("hrms.EngagementEvent", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("status", models.CharField(max_length=180, blank=True)),
                ("attendance", models.CharField(max_length=180, blank=True)),
                ("score", models.PositiveIntegerField(default=0)),
                ("feedback", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","event","employee"], name="hr_eng_eventparticipant")]},
        ),
        CreateEngagementModel(
            name="EngagementExpense",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("event", models.ForeignKey("hrms.EngagementEvent", models.PROTECT, related_name="+")),
                ("category", models.ForeignKey("hrms.EngagementExpenseCategory", models.PROTECT, related_name="+")),
                ("code", models.CharField(max_length=180, blank=True)),
                ("vendor", models.CharField(max_length=180, blank=True)),
                ("invoice", models.CharField(max_length=180, blank=True)),
                ("incurred", models.DateField()),
                ("billed", models.DateField()),
                ("amount", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("approved", models.DecimalField(max_digits=18, decimal_places=2, default=0)),
                ("author", models.UUIDField()),
                ("status", models.CharField(max_length=180, blank=True)),
                ("payment", models.CharField(max_length=180, blank=True)),
                ("paid", models.DateField(null=True)),
                ("note", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","code"], name="hr_eng_expense")]},
        ),
        CreateEngagementModel(
            name="EngagementAttachment",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("target", models.UUIDField()),
                ("content", models.BinaryField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","target"], name="hr_eng_attachment")]},
        ),
        CreateEngagementModel(
            name="EngagementAnnouncement",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("start", models.DateField()),
                ("end", models.DateField()),
                ("scope", models.CharField(max_length=180, blank=True)),
                ("value", models.CharField(max_length=180, blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("author", models.UUIDField()),
            ],
        ),
        CreateEngagementModel(
            name="EngagementAnnouncementReceipt",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("announcement", models.ForeignKey("hrms.EngagementAnnouncement", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","announcement","employee"], name="hr_eng_announcementreceipt")]},
        ),
        CreateEngagementModel(
            name="EngagementPrivacyPreference",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("birthday", models.BooleanField(default=False)),
                ("anniversary", models.BooleanField(default=False)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","employee"], name="hr_eng_privacypreference")]},
        ),
        CreateEngagementModel(
            name="EngagementRecognition",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("kind", models.ForeignKey("hrms.EngagementRewardType", models.PROTECT, related_name="+")),
                ("author", models.UUIDField()),
                ("details", models.TextField(blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementAppreciation",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("author", models.UUIDField()),
                ("details", models.TextField(blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementSurvey",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("start", models.DateField()),
                ("end", models.DateField()),
                ("scope", models.CharField(max_length=180, blank=True)),
                ("value", models.CharField(max_length=180, blank=True)),
                ("anonymous", models.BooleanField(default=False)),
                ("status", models.CharField(max_length=180, blank=True)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementSurveyQuestion",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("survey", models.ForeignKey("hrms.EngagementSurvey", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("kind", models.CharField(max_length=180, blank=True)),
                ("options", models.JSONField(default=list)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementSurveyResponse",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("survey", models.ForeignKey("hrms.EngagementSurvey", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)),
                ("answers", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","survey","employee"], name="hr_eng_surveyresponse")]},
        ),
        CreateEngagementModel(
            name="EngagementSuggestion",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("response", models.TextField(blank=True)),
            ],
        ),
        CreateEngagementModel(
            name="EngagementWelfare",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("scope", models.CharField(max_length=180, blank=True)),
                ("value", models.CharField(max_length=180, blank=True)),
                ("start", models.DateField()),
                ("end", models.DateField()),
                ("parent", models.ForeignKey("hrms.EngagementWelfare", models.PROTECT, related_name="+", null=True)),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("response", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","parent","employee"], name="hr_eng_welfare")]},
        ),
    ]
