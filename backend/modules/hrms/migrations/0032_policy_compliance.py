from django.db import migrations, models


class CreateComplianceModel(migrations.CreateModel):
    """Clone tenant and timestamp fields from the preceding historical state."""

    def state_forwards(self, app_label, state):
        source = state.models[app_label, "payslip"]
        inherited = ("id", "tenant", "created_at", "updated_at")
        fields = [(key, source.fields[key].clone()) for key in inherited]
        operation = migrations.CreateModel(self.name, fields + self.fields, options=self.options)
        operation.state_forwards(app_label, state)


class Migration(migrations.Migration):
    dependencies = [("hrms", "0031_payroll_management")]
    operations = [
        CreateComplianceModel(
            name="ComplianceMaster",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("kind", models.CharField(max_length=180, blank=True)),
                ("code", models.CharField(max_length=180, blank=True)),
                ("title", models.CharField(max_length=180, blank=True)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
                ("template", models.TextField(blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","kind","code"], name="hr_pol_compliancemaster")]},
        ),
        CreateComplianceModel(
            name="ComplianceEvent",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("resource", models.CharField(max_length=180, blank=True)),
                ("target", models.UUIDField()),
                ("actor", models.UUIDField()),
                ("action", models.CharField(max_length=180, blank=True)),
                ("note", models.TextField(blank=True)),
            ],
        ),
        CreateComplianceModel(
            name="CompanyPolicy",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("category", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("kind", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","title"], name="hr_pol_companypolicy")]},
        ),
        CreateComplianceModel(
            name="PolicyVersion",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("policy", models.ForeignKey("hrms.CompanyPolicy", models.PROTECT, related_name="+")),
                ("number", models.PositiveIntegerField()),
                ("author", models.UUIDField()),
                ("status", models.CharField(max_length=180, blank=True)),
                ("effective", models.DateField()),
                ("content", models.BinaryField(default=bytes)),
                ("digest", models.CharField(max_length=180, blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","policy","number"], name="hr_pol_policyversion")]},
        ),
        CreateComplianceModel(
            name="PolicyAudience",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("version", models.ForeignKey("hrms.PolicyVersion", models.PROTECT, related_name="+")),
                ("scope", models.CharField(max_length=180, blank=True)),
                ("value", models.CharField(max_length=180, blank=True)),
                ("days", models.PositiveIntegerField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","version","scope","value"], name="hr_pol_policyaudience")]},
        ),
        CreateComplianceModel(
            name="PolicyAssignment",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("version", models.ForeignKey("hrms.PolicyVersion", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("deadline", models.DateField()),
                ("opened", models.DateTimeField(null=True)),
                ("acknowledged", models.DateTimeField(null=True)),
                ("digest", models.CharField(max_length=180, blank=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","version","employee"], name="hr_pol_policyassignment")]},
        ),
        CreateComplianceModel(
            name="ComplianceEntry",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("title", models.CharField(max_length=180, blank=True)),
                ("category", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("kind", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("frequency", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("officer", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("due", models.DateField()),
                ("status", models.CharField(max_length=180, blank=True)),
                ("previous", models.ForeignKey("hrms.ComplianceEntry", models.PROTECT, related_name="+", null=True)),
                ("receipt", models.TextField(blank=True)),
                ("content", models.BinaryField(default=bytes)),
                ("submitted_by", models.UUIDField(null=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","previous"], name="hr_pol_complianceentry")]},
        ),
        CreateComplianceModel(
            name="ComplianceReminder",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("entry", models.ForeignKey("hrms.ComplianceEntry", models.PROTECT, related_name="+")),
                ("due", models.DateField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","entry","due"], name="hr_pol_compliancereminder")]},
        ),
        CreateComplianceModel(
            name="StatutorySubmission",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("form", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)),
                ("joining", models.ForeignKey("hrms.JoiningForm", models.PROTECT, related_name="+", null=True)),
                ("number", models.PositiveIntegerField()),
                ("reference", models.CharField(max_length=180, blank=True)),
                ("receipt", models.TextField(blank=True)),
                ("content", models.BinaryField(default=bytes)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("author", models.UUIDField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","company","form","reference","number"], name="hr_pol_statutorysubmission")]},
        ),
        CreateComplianceModel(
            name="EmployeeGrievance",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("category", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("officer", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("content", models.BinaryField(default=bytes)),
            ],
        ),
        CreateComplianceModel(
            name="DisciplinaryIncident",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("category", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("incident", models.DateField()),
                ("author", models.UUIDField()),
                ("details", models.TextField(blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
            ],
        ),
        CreateComplianceModel(
            name="EmployeeNotice",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("incident", models.ForeignKey("hrms.DisciplinaryIncident", models.PROTECT, related_name="+")),
                ("template", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("kind", models.CharField(max_length=180, blank=True)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
                ("author", models.UUIDField()),
                ("due", models.DateField()),
                ("content", models.BinaryField(default=bytes)),
            ],
        ),
        CreateComplianceModel(
            name="CommitteeMember",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("committee", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("start", models.DateField()),
                ("end", models.DateField()),
                ("chair", models.BooleanField(default=False)),
                ("status", models.CharField(max_length=180, blank=True)),
                ("proposed_by", models.UUIDField()),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","committee","employee","start"], name="hr_pol_committeemember")]},
        ),
        CreateComplianceModel(
            name="ConfidentialCase",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("committee", models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("respondent", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("status", models.CharField(max_length=180, blank=True)),
                ("details", models.TextField(blank=True)),
            ],
        ),
        CreateComplianceModel(
            name="CaseAssignment",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.ConfidentialCase", models.PROTECT, related_name="+")),
                ("member", models.ForeignKey("hrms.CommitteeMember", models.PROTECT, related_name="+")),
                ("active", models.BooleanField(default=True)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["tenant","case","member"], name="hr_pol_caseassignment")]},
        ),
        CreateComplianceModel(
            name="ConfidentialEvidence",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("case", models.ForeignKey("hrms.ConfidentialCase", models.PROTECT, related_name="+")),
                ("owner", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("content", models.BinaryField(default=bytes)),
            ],
        ),
    ]
