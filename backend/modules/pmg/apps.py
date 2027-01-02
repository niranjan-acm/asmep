from django.apps import AppConfig


class PmgConfig(AppConfig):
    name = "modules.pmg"
    label = "pmg"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from modules.pmg.providers import register_provider

        register_provider()
