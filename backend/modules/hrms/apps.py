from django.apps import AppConfig


class HrmsConfig(AppConfig):
    name = "modules.hrms"
    label = "hrms"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from modules.hrms.providers import register_provider

        register_provider()
