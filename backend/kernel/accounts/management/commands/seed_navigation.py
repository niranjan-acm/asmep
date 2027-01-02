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

LEAVE_MASTERS = {"leave-type-master", "leave-policy", "holiday-calendar"}
EXIT_MASTERS = {
    "separation-type-master",
    "separation-reason-master",
    "notice-period-policy",
    "exit-checklist-master",
    "clearance-department-master",
    "exit-interview-questionnaire",
    "ff-settlement-policy",
    "gratuity-configuration",
    "exit-document-template",
}
ENGAGEMENT_MASTERS = {
    "engagement-category-master",
    "event-type-master",
    "expense-category-master",
    "reward-recognition-master",
    "engagement-policy",
}
COMPLIANCE_MASTERS = {
    "policy-category-master",
    "policy-type-master",
    "compliance-category-master",
    "compliance-type-master",
    "compliance-frequency-master",
    "statutory-form-master",
    "grievance-category-master",
    "disciplinary-action-master",
    "committee-master",
    "notice-template-master",
}
PAYROLL_MASTERS = {
    "Salary Component Master",
    "Salary Structure Template",
    "Payroll Policy",
    "Payroll Calendar",
    "Statutory Configuration",
    "Tax Configuration",
    "Overtime Rate Master",
    "Deduction Rules",
    "Loan & Advance Type",
    "Reimbursement Category",
    "Bonus & Incentive Type",
    "Bank Payment Configuration",
}


def menu_code(label):
    return "ctc" if label == "Employee Salary" else slugify(label)


ATTENDANCE_CODE = "attendance-shift-management"
ATTENDANCE_LABEL = "Attendance Management"
OLD_ATTENDANCE_LABEL = "Attendance & Shift Management"


def hrms_parent_code(label):
    return ATTENDANCE_CODE if label == ATTENDANCE_LABEL else slugify(label)


MOVES = {
    **dict.fromkeys(LEAVE_MASTERS, "core-master-setup"),
    "shifts": ATTENDANCE_CODE,
    "geo-fencing": ATTENDANCE_CODE,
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
        parser.add_argument("--attendance-only", action="store_true")
        parser.add_argument("--payroll-only", action="store_true")
        parser.add_argument("--leave-only", action="store_true")
        parser.add_argument("--compliance-only", action="store_true")
        parser.add_argument("--engagement-only", action="store_true")
        parser.add_argument("--exit-only", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        tenant = options["tenant"]
        data = json.loads(Path(__file__).with_name("navigation.json").read_text(encoding="utf-8"))
        with tenant_context(tenant):
            users = User.objects.filter(tenant_id=tenant, is_active=True, tenant__is_active=True)
            admin = users.filter(role="admin").order_by("pk").first()
            if not admin:
                raise CommandError("An existing active tenant administrator is required.")
            if options["exit_only"]:
                modes = (
                    "activate",
                    "attendance_only",
                    "leave_only",
                    "payroll_only",
                    "compliance_only",
                    "engagement_only",
                )
                if any(options[key] for key in modes):
                    raise CommandError("Select exit setup alone.")
                for code in ("core-master-setup", "exit-management"):
                    self.update_group(admin, data, options["dry_run"], code, exits=True)
                return
            if options["engagement_only"]:
                modes = ("activate", "attendance_only", "leave_only", "payroll_only", "compliance_only")
                if any(options[key] for key in modes):
                    raise CommandError("Select engagement setup alone.")
                for code in ("core-master-setup", "employee-engagement"):
                    self.update_group(admin, data, options["dry_run"], code, engagement=True)
                return
            if options["compliance_only"]:
                if any(options[key] for key in ("activate", "attendance_only", "leave_only", "payroll_only")):
                    raise CommandError("Select compliance setup alone.")
                for code in ("core-master-setup", "hr-policies-compliance"):
                    self.update_group(admin, data, options["dry_run"], code, compliance=True)
                return
            if options["payroll_only"]:
                if options["activate"] or options["attendance_only"] or options["leave_only"]:
                    raise CommandError("Payroll setup cannot be combined with other modes.")
                for code in ("core-master-setup", "payroll-compensation"):
                    self.update_group(admin, data, options["dry_run"], code)
                return
            if options["attendance_only"] or options["leave_only"]:
                if options["activate"] or (options["attendance_only"] and options["leave_only"]):
                    raise CommandError("Select exactly one menu without account activation.")
                code = "leave-management" if options["leave_only"] else ATTENDANCE_CODE
                self.update_group(admin, data, options["dry_run"], code)
                return
            if options["dry_run"]:
                module = ModuleMaster.objects.filter(module_code="HRMS").first()
                if module:
                    for label, _, children in next(item for item in data if item["name"] == "HRMS")["menus"]:
                        code = hrms_parent_code(label)
                        if code not in MOVES.values():
                            continue
                        parent = self.hrms_parent(admin, module, code, preview=True)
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
                            else menu_code(child)
                        )
                        self.menu(admin, module, parent, child, "", n, code)
            if options["activate"]:
                self.activate(users, admin)
            self.stdout.write("Navigation ready.")

    def hrms_parent(self, admin, module, code, *, preview):
        rows = MenuMaster.objects.filter(module=module)
        if code != ATTENDANCE_CODE:
            return rows.filter(menu_code=code).first()
        matches = rows.filter(Q(menu_code=code) | Q(parent=None, label__in=[OLD_ATTENDANCE_LABEL, ATTENDANCE_LABEL]))
        if not preview:
            matches = matches.select_for_update()
        candidates = list(matches[:2])
        if not candidates:
            return None
        row = candidates[0]
        if len(candidates) > 1 or row.parent_id or row.menu_code not in (None, code):
            raise CommandError("Conflicting attendance parent. Review the existing menu codes.")
        if row.menu_code is None or row.label == OLD_ATTENDANCE_LABEL:
            self.stdout.write("Update Attendance Management, retaining its ID and permissions.")
            # Preview child moves against the proposed parent without persisting it.
            row.menu_code = code
            row.label = ATTENDANCE_LABEL
            if not preview:
                row.save(update_fields=["menu_code", "label", "updated_at"])
                record_audit(actor=admin, action="seed_label", entity_type=row._meta.label, entity_id=row.pk)
        return row

    def update_group(self, admin, data, preview, parent_code, *, compliance=False, engagement=False, exits=False):
        module = ModuleMaster.objects.filter(module_code="HRMS").first()
        parent = self.hrms_parent(admin, module, parent_code, preview=preview) if module else None
        if not module or not parent or parent.parent_id:
            raise CommandError(f"Existing HRMS parent required for {parent_code}.")
        groups = next(item["menus"] for item in data if item["name"] == "HRMS")
        if parent_code == "leave-management":
            core = MenuMaster.objects.filter(module=module, menu_code="core-master-setup", parent=None).first()
            if not core:
                raise CommandError("Existing HRMS parent required for core-master-setup.")
            masters = next(names for label, _, names in groups if slugify(label) == core.menu_code)
            for index, label in enumerate(masters):
                code = slugify(label)
                if code not in LEAVE_MASTERS:
                    continue
                if not self.relocate(admin, module, core, label, index, code, preview=preview):
                    self.stdout.write(f"Add {label} to {core.label} at {index}")
                    if not preview:
                        self.menu(admin, module, core, label, "", index, code)
        children = next(names for label, _, names in groups if hrms_parent_code(label) == parent_code)
        for index, label in enumerate(children):
            selected = slugify(label) in COMPLIANCE_MASTERS if compliance else label in PAYROLL_MASTERS
            if exits:
                selected = slugify(label) in EXIT_MASTERS
            if engagement:
                selected = slugify(label) in ENGAGEMENT_MASTERS
            if parent_code == "core-master-setup" and not selected:
                continue
            code = menu_code(label)
            labels = [label, "CTC"] if code == "ctc" else [label]
            matches = MenuMaster.objects.filter(module=module).filter(
                Q(menu_code=code) | Q(parent=parent, label__in=labels, menu_code=None)
            )
            if matches.count() > 1:
                raise CommandError(f"Ambiguous menu for {label}.")
            row = matches.first()
            if row and code == "ctc" and row.label == "CTC" and row.parent_id == parent.pk:
                self.stdout.write("Rename CTC to Employee Salary, retaining its ID and permissions.")
                if not preview:
                    row.label = label
                    row.save(update_fields=["label", "updated_at"])
                    record_audit(actor=admin, action="seed_label", entity_type=row._meta.label, entity_id=row.pk)
                else:
                    continue
            if row and (row.parent_id != parent.pk or row.label != label):
                self.stdout.write(f"Preserving custom menu {label}.")
                continue
            if row and row.sort_order == index and row.menu_code == code:
                continue
            self.stdout.write(f"{'Update' if row else 'Add'} {label} at {index}")
            if preview:
                continue
            if not row:
                self.menu(admin, module, parent, label, "", index, code)
                continue
            previous = row.sort_order
            row.menu_code = code
            row.sort_order = index
            row.save(update_fields=["menu_code", "sort_order", "updated_at"])
            record_audit(
                actor=admin,
                action="seed_order",
                entity_type=row._meta.label,
                entity_id=row.pk,
                changes={"previous_order": previous, "order": index},
            )
        self.stdout.write("Preview only. No writes." if preview else f"{parent.label} navigation ready.")

    def relocate(self, admin, module, parent, label, index, code, *, preview=False):
        if module.module_code != "HRMS" or code not in MOVES:
            return None
        if parent and parent.menu_code != MOVES[code]:
            raise CommandError(f"Unexpected parent for {code}.")
        source = "leave-management" if code in LEAVE_MASTERS else "core-master-setup"
        legacy = Q(menu_code=None, label=label, parent__menu_code=source)
        if code in LEAVE_MASTERS:
            legacy |= Q(label=label, parent__menu_code__in=[source, MOVES[code]])
        # The legacy parent lookup adds a nullable join that PostgreSQL cannot lock.
        candidates = (
            MenuMaster.objects.select_for_update(of=("self",))
            .filter(module=module)
            .filter(Q(menu_code=code) | legacy)
        )
        rows = list(candidates[:2])
        if len(rows) > 1:
            raise CommandError(f"Ambiguous HRMS menu for {code}.")
        if not rows:
            return None
        child = rows[0]
        if code in LEAVE_MASTERS and (child.label != label or child.menu_code not in (None, code)):
            self.stdout.write(f"Skipped custom menu {label}.")
            return child
        if parent and child.parent_id == parent.pk:
            if code in LEAVE_MASTERS and (child.menu_code != code or child.sort_order != index):
                self.stdout.write(f"Update {label} at {index}")
                if not preview:
                    previous = child.sort_order
                    child.menu_code = code
                    child.sort_order = index
                    child.save(update_fields=["menu_code", "sort_order", "updated_at"])
                    record_audit(
                        actor=admin,
                        action="seed_order",
                        entity_type=child._meta.label,
                        entity_id=child.pk,
                        changes={"previous_order": previous, "order": index},
                    )
            return child
        if not child.parent_id or child.parent.menu_code != source:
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
        if parent is None and module.module_code == "HRMS" and label == ATTENDANCE_LABEL:
            code = ATTENDANCE_CODE
            existing_parent = self.hrms_parent(admin, module, code, preview=False)
            if existing_parent:
                return existing_parent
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
