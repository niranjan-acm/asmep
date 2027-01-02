"""Initialize one new production tenant using the existing setup commands."""

import os
from io import StringIO
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from kernel.tenancy.models import Tenant


class Command(BaseCommand):
    help = "Create a new tenant and activate its first Super Admin from BOOTSTRAP_* variables."

    def handle(self, *args: Any, **options: Any) -> None:
        name = os.environ.get("BOOTSTRAP_TENANT_NAME", "").strip()
        slug = os.environ.get("BOOTSTRAP_TENANT_SLUG", "").strip()
        username = get_user_model().normalize_username(
            os.environ.get("BOOTSTRAP_ADMIN_USERNAME", "").strip()
        )
        password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
        for key, value in (
            ("TENANT_NAME", name),
            ("TENANT_SLUG", slug),
            ("ADMIN_USERNAME", username),
            ("ADMIN_PASSWORD", password),
        ):
            if not value.strip():
                raise CommandError(f"BOOTSTRAP_{key} is required.")

        with transaction.atomic():
            # Never grant privileges or reset credentials on an existing tenant.
            if Tenant.objects.filter(slug=slug).exists():
                self.stdout.write("Tenant already exists. Setup skipped. No changes made.")
                return

            user_model = get_user_model()
            try:
                Tenant(name=name, slug=slug).full_clean()
                user_model._meta.get_field("username").clean(username, user_model())
            except ValidationError as exc:
                raise CommandError("Invalid tenant name, slug or admin username.") from exc
            if user_model.objects.filter(username=username).exists():
                raise CommandError("Admin username already exists. Choose a different username.")

            # Keep the password out of command-line arguments and suppress nested output.
            output = {"stdout": StringIO(), "stderr": StringIO()}
            call_command(
                "bootstrap_hrms",
                tenant_name=name,
                tenant_slug=slug,
                admin_username=username,
                admin_password=password,
                demo=False,
                **output,
            )
            tenant_id = Tenant.objects.get(slug=slug).pk
            call_command("seed_navigation", tenant=tenant_id, activate=True, **output)
            call_command("seed_organization_roles", tenant=tenant_id, **output)

        self.stdout.write(self.style.SUCCESS("Production setup complete. Super Admin activated."))
