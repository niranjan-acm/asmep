from django.apps import AppConfig


class DisciplinesConfig(AppConfig):
    name = "modules.disciplines"
    label = "disciplines"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        # Each discipline registers itself on import. Adding one = add a folder + one line here.
        from modules.disciplines.architecture import config as _a  # noqa: F401
        from modules.disciplines.electrical import config as _e  # noqa: F401
        from modules.disciplines.mechanical import config as _m  # noqa: F401
        from modules.disciplines.plumbing import config as _p  # noqa: F401
        from modules.disciplines.structural import config as _s  # noqa: F401
