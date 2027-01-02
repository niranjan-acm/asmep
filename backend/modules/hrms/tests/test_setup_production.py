from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from kernel.accounts.management.commands import seed_navigation
from kernel.accounts.models import AccessRole, UserRole
from kernel.tenancy.context import tenant_context
from kernel.tenancy.models import Tenant
from modules.hrms.models import Company


class NavigationLockTests(SimpleTestCase):
    def test_relocate_locks_only_menu_rows_with_nullable_parent(self) -> None:
        code = next(iter(seed_navigation.MOVES))
        module = SimpleNamespace(module_code="HRMS")
        parent = SimpleNamespace(menu_code=seed_navigation.MOVES[code])
        with patch.object(seed_navigation, "MenuMaster") as menu:
            lock = menu.objects.select_for_update
            lock.return_value.filter.return_value.filter.return_value = []
            seed_navigation.Command().relocate(None, module, parent, "Test menu", 1, code)
            lock.assert_called_once_with(of=("self",))


class ProductionSetupTests(TestCase):
    def setUp(self) -> None:
        self.env = {
            "BOOTSTRAP_TENANT_NAME": "Setup Test",
            "BOOTSTRAP_TENANT_SLUG": "setup-test",
            "BOOTSTRAP_ADMIN_USERNAME": "setup_test_admin",
            "BOOTSTRAP_ADMIN_PASSWORD": "Test-only!p7Y9z2xV",
        }

    def run_setup(self) -> str:
        output = StringIO()
        with patch.dict("os.environ", self.env):
            call_command("setup_production", stdout=output, stderr=output)
        return output.getvalue()

    def test_setup_activates_one_admin_and_repeat_preserves_password(self) -> None:
        password = self.env["BOOTSTRAP_ADMIN_PASSWORD"]
        output = self.run_setup()
        self.assertNotIn(password, output)
        self.assertIn("Super Admin activated", output)
        tenant = Tenant.objects.get(slug="setup-test")
        admin = get_user_model().objects.get(tenant=tenant)
        self.assertEqual(admin.username, "setup_test_admin")
        self.assertTrue(admin.check_password(password))
        self.env["BOOTSTRAP_ADMIN_PASSWORD"] = "Another-test-only!93"
        self.assertIn("Setup skipped", self.run_setup())
        admin.refresh_from_db()
        self.assertTrue(admin.check_password(password))
        with tenant_context(tenant.pk):
            self.assertEqual(Company.objects.get().name, "Setup Test")
            assignment = UserRole.objects.get(user=admin, is_default=True, is_active=True)
            self.assertEqual(assignment.role.code, "SUPER_ADMIN")
            self.assertEqual(assignment.scope_type, "tenant")
            self.assertTrue(AccessRole.objects.filter(code="ACCESS_ADMIN").exists())

    def test_blank_password_is_rejected_before_creation(self) -> None:
        self.env["BOOTSTRAP_ADMIN_PASSWORD"] = " "
        with self.assertRaisesMessage(CommandError, "BOOTSTRAP_ADMIN_PASSWORD"):
            self.run_setup()
        self.assertFalse(Tenant.objects.filter(slug="setup-test").exists())

    def test_existing_tenant_is_never_adopted(self) -> None:
        tenant = Tenant.objects.create(name="Existing", slug="setup-test")
        self.assertIn("Setup skipped", self.run_setup())
        self.assertFalse(get_user_model().objects.filter(tenant=tenant).exists())

    def test_role_seed_failure_rolls_back_bootstrap(self) -> None:
        target = "kernel.accounts.management.commands.seed_organization_roles.Command.handle"
        with patch(target, side_effect=CommandError("role seed failed")):
            with self.assertRaisesMessage(CommandError, "role seed failed"):
                self.run_setup()
        self.assertFalse(Tenant.objects.filter(slug="setup-test").exists())
        self.assertFalse(get_user_model().objects.filter(username="setup_test_admin").exists())
