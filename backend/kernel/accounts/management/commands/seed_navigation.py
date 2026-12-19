import json
from pathlib import Path
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils.text import slugify

from kernel.accounts.models import AccessRole, MenuMaster, ModuleMaster, RolePermission, User, UserRole
from kernel.audit.services import record_audit
from kernel.tenancy.context import tenant_context

MOVES = {
    "shifts": "attendance-shift-management",
    "geo-fencing": "attendance-shift-management",
    "kra": "performance-management",
    "kpi": "performance-management",
}


def inherited_changes(module, child, destination):
    """Count roles whose effective actions differ without writing permission rows."""
    from kernel.rbac.policy import ACTIONS

    rules = {}
    for rule in RolePermission.objects.filter(module=module, is_active=True):
        rules.setdefault(rule.role_id, {})[rule.menu_id] = (
            tuple(action for action in ACTIONS if getattr(rule, "can_" + action)) if rule.can_view else ()
        )

    def rights(grants, parent):
        if not module.is_active or not child.is_active or not parent or not parent.is_active:
            return ()
        return grants.get(child.pk, grants.get(parent.pk, grants.get(None, ())))

    return sum(rights(grants, child.parent) != rights(grants, destination) for grants in rules.values())


def fetch(model, actor, defaults, **keys):
    row, created = model.objects.get_or_create(defaults=defaults, **keys)
    if created:
        record_audit(actor=actor, action="seed", entity_type=row._meta.label, entity_id=row.pk)
    return row


class Command(BaseCommand):
    help = "Seed tenant navigation. Explicit activation provisions existing logins."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", required=True, type=UUID)
        parser.add_argument("--activate", action="store_true")
        parser.add_argument("--dry-run", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        tenant = options["tenant"]
        data = json.loads(Path(__file__).with_name("navigation.json").read_text(encoding="utf-8"))
        with tenant_context(tenant):
            users = User.objects.filter(tenant_id=tenant, is_active=True, tenant__is_active=True)
            admin = users.filter(role="admin").order_by("pk").first()
            if not admin:
                raise CommandError("An existing active tenant administrator is required.")
            if options["dry_run"]:
                module = ModuleMaster.objects.filter(module_code="HRMS").first()
                if module:
                    for label, _, children in next(item for item in data if item["name"] == "HRMS")["menus"]:
                        if slugify(label) not in MOVES.values():
                            continue
                        parent = MenuMaster.objects.filter(module=module, menu_code=slugify(label)).first()
                        for index, child in enumerate(children):
                            self.relocate(admin, module, parent, child, index, slugify(child), preview=True)
                self.stdout.write(f"{len(data)} modules, {sum(len(m['menus']) for m in data)} menus. No writes.")
                return
            for i, item in enumerate(data):
                module = fetch(
                    ModuleMaster,
                    admin,
                    dict(module_name=item["name"], icon=item["icon"], sort_order=i),
                    module_code=item["name"].upper(),
                )
                for j, (label, icon, children) in enumerate(item["menus"]):
                    parent = self.menu(admin, module, None, label, icon, j)
                    for n, child in enumerate(children):
                        code = (
                            slugify(label) + "-" + slugify(child)
                            if module.module_code == "ENGINEERING"
                            else slugify(child)
                        )
                        self.menu(admin, module, parent, child, "", n, code)
            if options["activate"]:
                self.activate(users, admin)
            self.stdout.write("Navigation ready.")

    def relocate(self, admin, module, parent, label, index, code, *, preview=False):
        if module.module_code != "HRMS" or code not in MOVES:
            return None
        if parent and parent.menu_code != MOVES[code]:
            raise CommandError(f"Unexpected parent for {code}.")
        candidates = (
            MenuMaster.objects.select_for_update()
            .filter(module=module)
            .filter(Q(menu_code=code) | Q(menu_code=None, label=label, parent__menu_code="core-master-setup"))
        )
        rows = list(candidates[:2])
        if len(rows) > 1:
            raise CommandError(f"Ambiguous HRMS menu for {code}.")
        if not rows:
            return None
        child = rows[0]
        if parent and child.parent_id == parent.pk:
            return child
        if not child.parent_id or child.parent.menu_code != "core-master-setup":
            self.stdout.write(f"Skipped custom placement of {label}.")
            return child
        count = inherited_changes(module, child, parent)
        self.stdout.write(f"{label} -> {MOVES[code]} | roles with changed actions: {count}")
        if not preview:
            old = child.parent_id
            child.parent = parent
            child.menu_code = code
            child.sort_order = index
            child.save(update_fields=["parent", "menu_code", "sort_order", "updated_at"])
            record_audit(
                actor=admin,
                action="move_menu",
                entity_type=child._meta.label,
                entity_id=child.pk,
                changes={"previous_parent": str(old), "parent": str(parent.pk), "affected_roles": count},
            )
        return child

    def menu(self, admin, module, parent, label, icon, index, code=None):
        code = code or slugify(label)
        if parent:
            moved = self.relocate(admin, module, parent, label, index, code)
            if moved:
                return moved
        existing = MenuMaster.objects.filter(module=module, parent=parent, label=label, menu_code=None)
        if existing.count() > 1:
            raise CommandError("Ambiguous existing menu.")
        row = existing.first()
        if row:
            row.menu_code = code
            row.save(update_fields=["menu_code", "updated_at"])
            record_audit(actor=admin, action="seed_code", entity_type=row._meta.label, entity_id=row.pk)
            return row
        return fetch(
            MenuMaster,
            admin,
            dict(label=label, parent=parent, icon=icon, sort_order=index),
            module=module,
            menu_code=code,
        )

    def activate(self, users, admin):
        def system(code, name):
            role = fetch(AccessRole, admin, dict(name=name, is_system=True), code=code)
            if not role.is_system or not role.is_active:
                raise CommandError("Review conflicting system role.")
            return role

        employee = system("EMPLOYEE", "Employee")
        owner = system("SUPER_ADMIN", "Super Admin")
        for module in ModuleMaster.objects.all():
            fetch(
                RolePermission,
                admin,
                dict(can_view=True, can_add=True, can_edit=True, can_delete=True, can_approve=True),
                role=owner,
                module=module,
                menu=None,
            )
            if module.module_code == "HRMS":
                for code in ("mobile-punch", "regularization", "leave-balance", "applications", "payslips"):
                    menu = MenuMaster.objects.get(module=module, menu_code=code)
                    fetch(
                        RolePermission,
                        admin,
                        dict(
                            can_view=True,
                            can_add=code in ("mobile-punch", "regularization", "applications"),
                            can_edit=code == "applications",
                        ),
                        role=employee,
                        module=module,
                        menu=menu,
                    )
        for user in users:
            if user.role == "admin":
                fetch(
                    UserRole,
                    admin,
                    dict(
                        assigned_by=admin, is_default=not UserRole.objects.filter(user=user, is_default=True).exists()
                    ),
                    user=user,
                    role=owner,
                    scope_type="tenant",
                )
            if users.filter(
                pk=user.pk, employee_profile__tenant_id=user.tenant_id, employee_profile__is_deleted=False
            ).exists():
                fetch(UserRole, admin, dict(assigned_by=admin), user=user, role=employee, scope_type="self")
