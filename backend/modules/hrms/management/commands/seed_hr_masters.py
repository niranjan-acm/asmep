from collections import Counter
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from kernel.accounts.models import User
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Branch,
    Company,
    Department,
    Designation,
    DocumentType,
    EmployeeStatus,
    EmploymentType,
    Grade,
    InterviewType,
    Language,
    Qualification,
    RecruitmentSource,
    Relationship,
    Skill,
)
from modules.hrms.services import master_catalogue as data
from modules.hrms.services.master_data import create

BASE = ("employment-types", "employee-statuses")
COMPANY = ("departments", "designations", "grades", "branches")
DEFAULTS = (
    BASE + ("departments", "designations", "grades") + ("qualifications", "document-types", "relationships", "skills")
)
RECRUITMENT = {
    "recruitment-sources": data.RECRUITMENT_SOURCES,
    "interview-types": data.INTERVIEW_TYPES,
}
MASTERS = DEFAULTS + ("branches", "languages", *RECRUITMENT)


def entries(master):
    if master in BASE:
        statuses = master == "employee-statuses"
        names = (
            ("Probation", "Confirmed", "Notice Period", "Resigned", "Terminated", "Retired")
            if statuses
            else ("Permanent", "Contract", "Intern", "Consultant", "Temporary")
        )
        for name in names:
            extra = {"is_terminal": name in ("Resigned", "Terminated", "Retired")} if statuses else {}
            yield name.upper().replace(" ", "_"), name, extra
    elif master in RECRUITMENT:
        for code, name in RECRUITMENT[master].items():
            yield code, name, {}
    elif master == "languages":
        for code, name in {
            "EN": "English",
            "HI": "Hindi",
            "MR": "Marathi",
            "GU": "Gujarati",
            "TA": "Tamil",
            "TE": "Telugu",
        }.items():
            yield code, name, {}
    elif master == "branches":
        for code, (name, city, state) in data.BRANCHES.items():
            yield code, name, {"city": city, "state": state, "is_head_office": False}
    elif master == "relationships":
        for code, name in data.RELATIONSHIPS.items():
            yield code, name, {}
    elif master == "skills":
        for category, items in data.SKILLS.items():
            for code, name in items.items():
                yield code, name, {"skill_category": category}
    elif master == "departments":
        for code, name in data.DEPARTMENTS.items():
            if code not in data.ENGINEERING_CHILDREN:
                yield code, name, {}
        for code in sorted(data.ENGINEERING_CHILDREN):
            yield code, data.DEPARTMENTS[code], {}
    elif master == "designations":
        for code, name in data.DESIGNATIONS.items():
            grade = data.DESIGNATION_GRADES.get(code)
            yield code, name, {"level": data.GRADE_RANKS[grade]} if grade else {}
    elif master == "grades":
        for code, name in data.GRADES.items():
            yield code, name, {"grade_level": data.GRADE_RANKS[code]}
    elif master == "qualifications":
        for level, items in data.QUALIFICATIONS.items():
            for code, name in items.items():
                yield code, name, {"qualification_level": level}
    elif master == "document-types":
        for category, items in data.DOCUMENTS.items():
            for code, name in items.items():
                yield (
                    code,
                    name,
                    {
                        "category": category,
                        "requires_verification": code in {"SALARY_SLIP", "SALARY_CERT", "EXPERIENCE", "RELIEVING"},
                    },
                )


FIELDS = {
    "recruitment-sources": (RecruitmentSource, "source_code", "source_name"),
    "interview-types": (InterviewType, "type_code", "type_name"),
    "languages": (Language, "language_code", "language_name"),
    "branches": (Branch, "branch_code", "branch_name"),
    "relationships": (Relationship, "relationship_code", "relationship_name"),
    "skills": (Skill, "skill_code", "skill_name"),
    "departments": (Department, "code", "name"),
    "designations": (Designation, "designation_code", "name"),
    "grades": (Grade, "grade_code", "grade_name"),
    "qualifications": (Qualification, "qualification_code", "qualification_name"),
    "document-types": (DocumentType, "document_code", "document_name"),
    "employment-types": (EmploymentType, "type_code", "type_name"),
    "employee-statuses": (EmployeeStatus, "status_code", "status_name"),
}


class Command(BaseCommand):
    help = "Seed HR masters. Use --company for defaults. Mumbai Office requires --company and --master branches."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", type=UUID, required=True)
        parser.add_argument("--company", type=UUID)
        parser.add_argument("--master", choices=MASTERS)
        parser.add_argument("--dry-run", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        with tenant_context(options["tenant"]):
            actor = (
                User.objects.select_for_update()
                .filter(tenant_id=options["tenant"], role="admin", is_active=True)
                .order_by("pk")
                .first()
            )
            if not actor:
                raise CommandError("Active administrator required.")
            company = None
            if options["company"]:
                company = Company.objects.select_for_update().filter(pk=options["company"], is_active=True).first()
                if not company:
                    raise CommandError("Select an active company in this tenant.")
            selected = options["master"]
            if selected in COMPANY and not company:
                raise CommandError("--company is required for this master.")
            masters = (selected,) if selected else (DEFAULTS if company else BASE)
            total = Counter()
            for master in masters:
                stats = self.seed(master, actor, company, options["dry_run"])
                total.update(stats)
                label = "missing" if options["dry_run"] else "created"
                self.stdout.write(
                    f"{master}: {stats[label]} {label}, {stats['skipped']} skipped, {stats['conflicts']} conflicts"
                )
            self.stdout.write(
                f"{total['missing']} missing rows. No writes."
                if options["dry_run"]
                else f"{total['created']} rows created"
            )

    def seed(self, master, actor, company, dry_run):
        model, code_field, name_field = FIELDS[master]
        scope = {"company": company} if master in COMPANY else {}
        rows = model.objects.filter(**scope)
        if model is Designation:
            # Designation names are unique across the tenant, including legacy rows.
            rows = model.objects.all()
        stats = Counter()
        engineering = None
        parent_ready = False
        for code, name, extra in entries(master):
            child = model is Department and code in data.ENGINEERING_CHILDREN
            code_match = Q(**{code_field + "__iexact": code})
            name_match = Q(**{name_field + "__iexact": name})
            if model is Designation:
                code_match &= Q(company=company) | Q(company__isnull=True)
                for alias in data.DESIGNATION_ALIASES.get(code, ()):
                    name_match |= Q(name__iexact=alias)
            matches = list(rows.filter(code_match | name_match))
            obj = matches[0] if len(matches) == 1 else None
            values = {**scope, code_field: code, name_field: name, **extra}
            if child:
                values["parent"] = engineering
            if child and not parent_ready:
                self.stdout.write(f"{master} {code}: missing or conflicting ENG parent")
                stats["conflicts"] += 1
                continue
            if matches:
                if (
                    not obj
                    or not obj.is_active
                    or any(getattr(obj, key) != value for key, value in values.items())
                    or (child and engineering is None)
                ):
                    self.stdout.write(f"{master} {code}: existing values differ or record is inactive, preserved")
                    stats["conflicts"] += 1
                    continue
                stats["skipped"] += 1
            elif dry_run:
                stats["missing"] += 1
            else:
                obj = create(model, actor=actor, **values)
                stats["created"] += 1
            if model is Department and code == "ENG":
                engineering = obj
                parent_ready = True
        return stats
