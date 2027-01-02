"""Repair known legacy conflicts before running seed_hr_masters."""

from collections import Counter
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from kernel.accounts.models import User
from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company, Designation, Grade
from modules.hrms.services import master_catalogue as data
from modules.hrms.services.master_data import update

from .seed_hr_masters import entries

LEGACY = {"ENG": 1, "ENG_MGR": 3, "HR_MGR": 3}
LEVEL_FIXES = {"PIP_DES", "ARCH", "JR_ARCH", "BIM_MODEL", "HR_HEAD", "HR_EXEC"}


def referenced(row) -> bool:
    """Check reverse foreign keys, including hidden and through table links."""
    for relation in row._meta.get_fields(include_hidden=True):
        if not relation.auto_created or not (relation.one_to_many or relation.one_to_one):
            continue
        model = relation.related_model
        if not hasattr(model, "tenant_id"):
            return True
        if model.objects.filter(tenant_id=row.tenant_id, **{relation.field.name: row}).exists():
            return True
    return False


def candidates(master, company, code, name):
    if master == "grades":
        return Grade.objects.filter(company=company).filter(Q(grade_code__iexact=code) | Q(grade_name__iexact=name))
    names = Q(name__iexact=name)
    for alias in data.DESIGNATION_ALIASES.get(code, ()):
        names |= Q(name__iexact=alias)
    scope = Q(company=company) | Q(company__isnull=True)
    return Designation.objects.filter(names | (scope & Q(designation_code__iexact=code)))


def repair(row, company, code, name, extra, options):
    if not row.is_active:
        return None, "inactive"
    if isinstance(row, Grade):
        if row.grade_name != name:
            return None, "grade name mismatch"
        if row.grade_code == code and row.grade_level == extra["grade_level"]:
            return {}, ""
        if (code, row.grade_code, name, row.grade_level) != ("L02", "G08", "Manager", 8):
            return None, "custom grade"
        if referenced(row):
            return None, "G08 is in use or dependencies need review"
        if not options["convert_manager"]:
            return None, "G08 Manager requires --convert-manager"
        return {"grade_code": code, **extra}, "G08 level 8 -> L02 level 3"

    if row.name != name:
        return None, "designation name mismatch"
    if row.company_id is None and row.designation_code is None and LEGACY.get(code) == row.level:
        if referenced(row):
            return None, "shared designation is in use or dependencies need review"
        if code not in options["adopt"]:
            return None, f"confirm company ownership with --adopt {code}"
        return {"company": company, "designation_code": code}, "assign company and code"
    if row.company_id != company.pk or row.designation_code != code:
        return None, "company or code mismatch"
    if row.level == extra.get("level", row.level):
        return {}, ""
    if code in LEVEL_FIXES and row.level == 1:
        return extra, f"level 1 -> {extra['level']}"
    return None, "custom level"


class Command(BaseCommand):
    help = "Preview legacy HR repairs. --apply updates eligible rows only. Missing rows require seed_hr_masters."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", required=True, type=UUID)
        parser.add_argument("--company", required=True, type=UUID)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--apply", action="store_true")
        parser.add_argument("--adopt", action="append", choices=sorted(LEGACY), default=[], help="Confirm ownership.")
        parser.add_argument("--convert-manager", action="store_true", help="Confirm unused G08 can become L02.")

    @transaction.atomic
    def handle(self, *args, **options):
        tenant = options["tenant"]
        apply = options["apply"]
        with tenant_context(tenant):
            companies = Company.objects.filter(pk=options["company"], is_active=True)
            admins = User.objects.filter(tenant_id=tenant, role="admin", is_active=True).order_by("pk")
            actor = (admins.select_for_update() if apply else admins).first()
            company = (companies.select_for_update() if apply else companies).first()
            if not actor or not company:
                raise CommandError("Active tenant administrator and company required.")
            for master in ("grades", "designations"):
                counts = Counter()
                for code, name, extra in entries(master):
                    rows = candidates(master, company, code, name)
                    matches = list(rows.select_for_update() if apply else rows)
                    if not matches:
                        counts["missing"] += 1
                        continue
                    changes, reason = None, "multiple matches"
                    if len(matches) == 1:
                        changes, reason = repair(matches[0], company, code, name, extra, options)
                    if changes is None:
                        counts["blocked"] += 1
                        self.stdout.write(f"{code} preserved: {reason}")
                    elif changes:
                        counts["eligible"] += 1
                        self.stdout.write(f"{code}: {reason}")
                        if apply:
                            try:
                                update(matches[0], actor=actor, **changes)
                            except DomainError as exc:
                                raise CommandError(f"{code}: {exc}. All repairs rolled back.") from exc
                    else:
                        counts["unchanged"] += 1
                self.stdout.write(
                    f"{master}: {counts['eligible']} eligible, {counts['blocked']} blocked, "
                    f"{counts['unchanged']} unchanged, {counts['missing']} missing"
                )
            self.stdout.write("Eligible repairs applied." if apply else "Preview only. No writes.")
