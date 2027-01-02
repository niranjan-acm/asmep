from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from kernel.accounts.models import AccessRole, User
from kernel.accounts.organization_roles import ORGANIZATION_ROLES, SYSTEM_ROLES
from kernel.audit.services import record_audit
from kernel.tenancy.context import tenant_context


class Command(BaseCommand):
    help = "Add missing tenant organization roles without granting permissions or assigning users."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", required=True, type=UUID)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        tenant = options["tenant"]
        preview = options["dry_run"]
        with tenant_context(tenant), transaction.atomic():
            admins = User.objects.filter(tenant_id=tenant, tenant__is_active=True, is_active=True, role="admin")
            if not preview:
                admins = admins.select_for_update()
            actor = admins.order_by("pk").first()
            if not actor:
                raise CommandError("An active tenant administrator is required.")
            existing = list(AccessRole.objects.filter(tenant_id=tenant))
            missing = []
            conflicts = 0
            unchanged = 0
            for code, name in (SYSTEM_ROLES | ORGANIZATION_ROLES).items():
                matches = [
                    role
                    for role in existing
                    if (role.code or "").strip().casefold() == code.casefold()
                    or role.name.strip().casefold() == name.casefold()
                ]
                protected = code in SYSTEM_ROLES
                if not matches:
                    if protected:
                        self.stdout.write(f"{code}: missing system role, managed by navigation activation")
                    else:
                        missing.append((code, name))
                    continue
                role = matches[0]
                if (
                    len(matches) != 1
                    or role.code != code
                    or role.name != name
                    or role.is_system != protected
                    or not role.is_active
                ):
                    self.stdout.write(f"{code}: conflicting or inactive role preserved")
                    conflicts += 1
                elif not protected:
                    unchanged += 1

            if preview:
                for code, name in missing:
                    self.stdout.write(f"Would add {code} ({name})")
            else:
                for code, name in missing:
                    role = AccessRole.objects.create(code=code, name=name, is_system=False, permissions=[])
                    record_audit(actor=actor, action="seed", entity_type=role._meta.label, entity_id=role.pk)
        result = "missing" if preview else "created"
        self.stdout.write(f"{len(missing)} {result}, {unchanged} unchanged, {conflicts} conflicts")
