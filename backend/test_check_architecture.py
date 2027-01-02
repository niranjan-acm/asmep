from pathlib import Path
from unittest import TestCase

from check_architecture import CALLBACKS, check_callbacks, check_config, violations

HRMS = Path("modules/hrms/services/profile.py")
KERNEL = Path("kernel/accounts/access.py")


class ArchitectureTests(TestCase):
    def test_direct_imports(self):
        for source in (
            "import os, modules.pmg.models as models",
            "from modules.pmg import interfaces",
            "from modules import pmg",
            "from ...pmg import interfaces",
            "def lookup():\n    from modules.pmg.interfaces import project_matches",
        ):
            with self.subTest(source=source):
                self.assertTrue(list(violations(HRMS, source)))

    def test_dynamic_imports(self):
        for source in (
            "importlib.import_module('modules.pmg.models')",
            "__import__(name='modules.pmg')",
            "from django.utils.module_loading import import_string as load\nload('modules.pmg.interfaces.fn')",
            "import_string(settings.MASTER_PROJECT_VALID)",
            "import_module(f'modules.{name}')",
            "import_module('.models', 'modules.pmg')",
        ):
            with self.subTest(source=source):
                self.assertTrue(list(violations(HRMS, source)))

    def test_kernel_boundary(self):
        self.assertTrue(list(violations(KERNEL, "from modules.hrms import interfaces")))
        self.assertTrue(list(violations(KERNEL, "import_string('modules.hrms.fn')")))
        self.assertFalse(list(violations(KERNEL, "import_string(settings.ROLE_SCOPE_LABELS)")))

    def test_local_and_kernel_imports(self):
        source = "from ..models import Employee\nfrom kernel.contracts.projects import projects\nimport kernel.events"
        self.assertFalse(list(violations(HRMS, source)))

    def test_shared_registry_and_peer_discipline(self):
        path = Path("modules/disciplines/mechanical/config.py")
        self.assertFalse(list(violations(path, "from modules.disciplines.registry import register")))
        self.assertTrue(list(violations(path, "from modules.disciplines.electrical import config")))

    def test_callback_targets(self):
        source = "\n".join(f"{key} = 'config.role_scopes.{value}'" for key, value in CALLBACKS.items())
        self.assertFalse(list(check_callbacks(source)))
        self.assertTrue(list(check_callbacks(source.replace("config.role_scopes", "modules.hrms"))))

    def test_linter_exceptions(self):
        header = "[importlinter:contract:modules-independent]\ntype = independence\n"
        self.assertFalse(list(check_config(header + "# ignored_imports")))
        for key in ("ignored_imports", "ignore_imports"):
            self.assertTrue(list(check_config(header + f"{key} = modules.hrms -> modules.pmg")))
