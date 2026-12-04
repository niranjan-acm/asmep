#!/usr/bin/env python3
"""Scaffold a new backend business module and wire it in.

Usage: python scripts/new_module.py <name>     (lowercase, e.g. quality)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

FILES = {
    "__init__.py": "",
    "apps.py": '''from django.apps import AppConfig


class {Cls}Config(AppConfig):
    name = "modules.{name}"
    label = "{name}"
    default_auto_field = "django.db.models.BigAutoField"
''',
    "models/__init__.py": "# Export models here. Inherit TenantOwnedModel from kernel.common.models.\n",
    "services/__init__.py": "# Write operations + business rules live here (never in views/serializers).\n",
    "selectors/__init__.py": "# Read/query logic lives here.\n",
    "api/__init__.py": "",
    "api/v1/__init__.py": "",
    "api/v1/urls.py": "urlpatterns: list = []\n",
    "interfaces.py": '"""PUBLIC surface of the {name} module. Other modules may only import from here."""\n',
    "events/__init__.py": "",
    "events/published.py": '"""Domain events published by {name}. Naming: {name}.<entity>.<verb>.v1"""\n',
    "events/handlers.py": 'from kernel.events.registry import subscribe  # noqa: F401\n\n# @subscribe("other.entity.verb.v1")\n# def on_something(payload: dict) -> None: ...\n',
    "tasks.py": "from celery import shared_task  # noqa: F401\n",
    "migrations/__init__.py": "",
    "tests/__init__.py": "",
    "tests/test_smoke.py": '''from django.apps import apps


def test_app_registered():
    assert apps.get_app_config("{name}").name == "modules.{name}"
''',
}


def insert_before(path: Path, marker: str, line: str) -> None:
    text = path.read_text()
    if line.strip() in text:
        return
    new = re.sub(rf"^([ \t]*){re.escape(marker)}", lambda m: f"{m.group(1)}{line}\n{m.group(0)}", text, count=1, flags=re.M)
    if new == text:
        raise SystemExit(f"marker {marker!r} not found in {path}")
    path.write_text(new)


def main() -> None:
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-z][a-z0-9_]*", sys.argv[1]):
        raise SystemExit(__doc__)
    name = sys.argv[1]
    cls = name.title().replace("_", "")
    base = BACKEND / "modules" / name
    if base.exists():
        raise SystemExit(f"module {name} already exists")
    for rel, tpl in FILES.items():
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(tpl.replace("{name}", name).replace("{Cls}", cls))
    insert_before(BACKEND / "config/settings/base.py", "# <new-module-apps>", f'    "modules.{name}",')
    insert_before(BACKEND / "config/urls.py", "# <new-module-urls>", f'    path("api/v1/{name}/", include("modules.{name}.api.v1.urls")),')
    insert_before(BACKEND / ".importlinter", "# <new-module-independence>", f"    modules.{name}")
    print(f"Created modules/{name} and wired settings, urls, import-linter.")
    print(f"Next: add models -> python manage.py makemigrations {name} -> add frontend feature if needed.")


if __name__ == "__main__":
    main()
