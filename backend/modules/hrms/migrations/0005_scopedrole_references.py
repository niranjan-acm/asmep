from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("hrms", "0004_scoped_roles"),
        ("auth", "0012_alter_user_first_name_max_length"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="scopedrole",
            name="user",
            field=models.ForeignKey(
                settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
            ),
        ),
        migrations.AddField(
            model_name="scopedrole",
            name="group",
            field=models.ForeignKey("auth.Group", on_delete=models.PROTECT, null=True, blank=True, related_name="+"),
        ),
        migrations.AddField(model_name="scopedrole", name="branch_id", field=models.UUIDField(null=True, blank=True)),
        migrations.AddField(model_name="scopedrole", name="project_id", field=models.UUIDField(null=True, blank=True)),
        migrations.AddField(
            model_name="scopedrole", name="is_active", field=models.BooleanField(default=True, db_default=True)
        ),
    ]
