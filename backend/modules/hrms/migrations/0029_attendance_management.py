import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("hrms", "0028_appointment")]
    operations = [
        migrations.CreateModel(
            name="AttendancePeriod",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT)),
                ("month", models.DateField()),
                ("locked", models.BooleanField(default=False)),
                ("reason", models.CharField(max_length=255)),
            ],
            options={"constraints": [models.UniqueConstraint(fields=["company", "month"], name="hr_att_month")]},
        ),
        migrations.CreateModel(
            name="AttendancePolicy",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", models.PROTECT, related_name="+")),
                ("company", models.ForeignKey("hrms.Company", models.PROTECT)),
                ("location", models.ForeignKey("hrms.Location", models.PROTECT, null=True)),
                ("effective", models.DateField()),
                ("start", models.TimeField()),
                ("end", models.TimeField()),
                ("full", models.PositiveSmallIntegerField()),
                ("half", models.PositiveSmallIntegerField()),
                ("grace", models.PositiveSmallIntegerField()),
                ("window", models.PositiveSmallIntegerField()),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["company", "location", "effective"], name="hr_att_site"),
                models.UniqueConstraint(
                    fields=["company", "effective"], condition=models.Q(location=None), name="hr_att_company"
                ),
            ]},
        ),
        migrations.AlterField("attendancepunch", "source", models.CharField(
            max_length=10, choices=[("biometric", "Biometric"), ("web", "Web"), ("import", "Excel")]
        )),
        migrations.AddField("attendance", "break_minutes", models.PositiveIntegerField(default=0)),
        migrations.AddField("attendance", "early_minutes", models.PositiveIntegerField(default=0)),
        migrations.AddField("attendance", "overtime_minutes", models.PositiveIntegerField(default=0)),
        migrations.AddField("attendance", "approved_overtime", models.PositiveIntegerField(default=0)),
        migrations.AddField("attendance", "work_mode", models.CharField(max_length=8, blank=True)),
    ]
