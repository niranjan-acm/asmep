from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0005_shared_access"), ("hrms", "0005_scopedrole_references")]
    # Only the Django model owner changes. Preserve existing role rows and join tables.
    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    "employeeaccess", "roles", models.ManyToManyField(blank=True, to="accounts.accessrole")
                ),
                migrations.AlterField(
                    "scopedrole", "role", models.ForeignKey(on_delete=models.PROTECT, to="accounts.accessrole")
                ),
                migrations.DeleteModel("AccessRole"),
            ]
        )
    ]
