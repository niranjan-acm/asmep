from argparse import ArgumentParser
from datetime import datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from kernel.accounts.models import User
from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Applicant,
    Candidate,
    Company,
    Department,
    Designation,
    Employee,
    InterviewFeedback,
    InterviewPanel,
    InterviewRound,
    InterviewSchedule,
    InterviewType,
    JobPosting,
)
from modules.hrms.services import candidate_service, interview_service, recruitment_service

POSITIONS = (
    ("BIM Modeler", "Architecture"),
    ("Electrical Design Engineer", "Electrical"),
    ("Mechanical Engineer", "Mechanical"),
    ("Civil Engineer", "Civil"),
    ("Structural Engineer", "Structural"),
    ("Architect", "Architecture"),
    ("Site Engineer", "Civil"),
    ("Project Manager", "Management"),
    ("HR Executive", "Human Resources"),
    ("Accounts Executive", "Accounts"),
)
FIRST = "Aditi Kabir Meera Rohan Diya Arjun Tara Nikhil Isha Vivek".split()
LAST = "Rao Desai Kapoor Shah Nair".split()
A = Applicant.Status
STAGES = (
    [A.SELECTED] * 5
    + [A.INTERVIEW] * 10
    + [A.APPLIED] * 8
    + [A.SCREENING] * 7
    + [A.SHORTLISTED] * 6
    + [A.HOLD] * 3
    + [A.REJECTED] * 4
    + [A.WITHDRAWN] * 2
)
DEMO = "[DEMO] Recruitment training"
VENUE = "[DEMO] Training room"


def _slots(company: Company, employee: Employee, direction: int, count: int) -> list[datetime]:
    zone = ZoneInfo(company.timezone)
    today = timezone.localdate(timezone=zone)
    busy = InterviewSchedule.objects.filter(
        Q(panel__employee=employee) | Q(coordinator=employee), status__in=["scheduled", "completed"]
    )
    result = []
    for offset in range(1, 32):
        day = today + timedelta(days=direction * offset)
        if day.weekday() in company.weekly_off_days:
            continue
        for hour in range(10, 17):
            start = datetime.combine(day, time(hour), tzinfo=zone)
            if not busy.filter(starts_at__lt=start + timedelta(minutes=30), ends_at__gt=start).exists():
                result.append(start)
                if len(result) == count:
                    return sorted(result)
    raise CommandError("Insufficient free interview slots. Choose another --panel-employee.")


def _audit(actor: User, obj, action: str) -> None:
    record_audit(actor=actor, entity_type=obj._meta.label, entity_id=obj.pk, action=action)


def _completed(
    actor: User, app: Applicant, kind: InterviewType, panel: Employee, start: datetime, selected: bool
) -> None:
    # Historical fixtures belong only to applications created in this transaction.
    interview = InterviewRound.objects.create(application=app, number=1, kind=kind)
    slot = InterviewSchedule.objects.create(
        round=interview,
        revision=1,
        starts_at=start,
        ends_at=start + timedelta(minutes=30),
        coordinator=panel,
        mode="offline",
        venue=VENUE,
        instructions=DEMO,
        status="completed",
    )
    member = InterviewPanel.objects.create(schedule=slot, employee=panel)
    feedback = InterviewFeedback.objects.create(
        member=member,
        technical=4,
        communication=4,
        experience=3,
        problem_solving=4,
        overall=4,
        recommendation="select" if selected else "next_round",
        remarks="[DEMO] Synthetic feedback generated for training.",
    )
    for obj in (interview, slot, member, feedback):
        _audit(actor, obj, "demo_create")
    app.status = A.INTERVIEW
    app.save(update_fields=["status", "updated_at"])
    _audit(actor, app, "move")
    recruitment_service.history(actor, app, "Round 1 completed", DEMO)


def _advance(
    actor: User, app: Applicant, index: int, kind: InterviewType, panel: Employee, slots: list[datetime]
) -> None:
    target = STAGES[index]
    if target == A.APPLIED:
        return
    if target in (A.HOLD, A.REJECTED, A.WITHDRAWN):
        recruitment_service.move_applicant(actor=actor, applicant=app, status=target, reason=DEMO)
        return
    for stage in (A.SCREENING, A.SHORTLISTED):
        app = recruitment_service.move_applicant(actor=actor, applicant=app, status=stage)
        if target == stage:
            return
    if index < 8:
        _completed(actor, app, kind, panel, slots[index], target == A.SELECTED)
        if target == A.SELECTED:
            recruitment_service.move_applicant(actor=actor, applicant=app, status=target)
        return
    slot = interview_service.schedule_interview(
        actor=actor,
        application=app,
        data={
            "kind": kind,
            "starts_at": slots[index],
            "duration": 30,
            "mode": "offline",
            "venue": VENUE,
            "instructions": DEMO,
            "panel": [panel],
            "coordinator": panel,
        },
    )
    invitation = slot.invitations.get(attempt=1)
    invitation.status = "void"
    invitation.save(update_fields=["status", "updated_at"])
    _audit(actor, invitation, "void")


def _jobs(actor: User, company: Company, marker: str) -> list[JobPosting]:
    departments = Department.objects.filter(company=company, is_active=True)
    designations = Designation.objects.filter(Q(company=company) | Q(company=None), is_active=True)
    jobs = []
    for title, department in POSITIONS:
        job = recruitment_service.save_job(
            actor=actor,
            data={
                "company": company,
                "title": f"[DEMO] {title}",
                "description": marker,
                "visibility": JobPosting.Visibility.EXTERNAL,
                "openings": 3,
                "department": departments.filter(name__iexact=department).first(),
                "designation": designations.filter(name__iexact=title).first(),
            },
        )
        jobs.append(recruitment_service.open_job(actor=actor, job=job))
    return jobs


class Command(BaseCommand):
    help = "Create one fictional recruitment dataset per company in a development database."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--tenant", type=UUID, required=True)
        parser.add_argument("--company", type=UUID)
        parser.add_argument("--panel-employee", help="Employee code for My Interviews")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options) -> str:
        if not options["dry_run"] and not settings.DEBUG:
            raise CommandError("Demo writes require DEBUG=True in a development environment.")
        try:
            with tenant_context(options["tenant"]), transaction.atomic():
                return self._seed(**options)
        except DomainError as exc:
            raise CommandError(str(exc)) from exc

    def _seed(self, tenant: UUID, company: UUID | None, panel_employee: str | None, dry_run: bool, **_) -> str:
        actor = (
            User.objects.filter(tenant_id=tenant, tenant__is_active=True, role="admin", is_active=True)
            .order_by("pk")
            .first()
        )
        if not actor:
            raise CommandError("Active tenant and administrator required.")
        companies = Company.objects.filter(is_active=True)
        if company:
            companies = companies.filter(pk=company)
        if not dry_run:
            companies = companies.select_for_update()
        choices = list(companies.order_by("pk")[:2])
        if len(choices) != 1:
            raise CommandError("Select one active company in this tenant with --company.")
        org = choices[0]
        marker = f"{DEMO} {org.pk.hex}"
        emails = [f"rec-demo-{org.pk.hex}-{i:02}@example.invalid" for i in range(1, 51)]
        jobs = JobPosting.objects.filter(company=org, description=marker)
        profiles = Candidate.objects.filter(Q(reference=marker) | Q(email__in=emails))
        if jobs.exists() or profiles.exists():
            existing = set(profiles.filter(reference=marker).values_list("email", flat=True))
            if jobs.count() == len(POSITIONS) and existing == set(emails):
                return "Demo already exists. No writes."
            raise CommandError("Partial demo or conflicting candidate found. No writes.")
        kind = InterviewType.objects.filter(is_active=True).order_by("pk").first()
        if not kind:
            raise CommandError("An active interview type is required.")
        staff = Employee.objects.filter(
            company=org, is_deleted=False, user__tenant_id=tenant, user__is_active=True
        ).exclude(status__in=["resigned", "terminated"])
        if panel_employee:
            staff = staff.filter(employee_code=panel_employee)
        if not dry_run:
            staff = staff.select_for_update()
        panel = staff.order_by("employee_code", "pk").first()
        if not panel:
            raise CommandError("Choose a company employee with an active login for the panel.")
        slots = _slots(org, panel, -1, 8) + _slots(org, panel, 1, 7)
        summary = (
            f"Company {org.pk}, panel {panel.employee_code}. "
            "10 vacancies, 50 candidates, 45 applications, 8 completed interviews with feedback, "
            "7 upcoming interviews, 5 selected candidates."
        )
        if dry_run:
            return f"Dry run. No writes. {summary}"
        vacancies = _jobs(actor, org, marker)
        for i, email in enumerate(emails):
            submit = i < len(STAGES)
            candidate = candidate_service.save(
                actor=actor,
                data={
                    "first_name": FIRST[i % len(FIRST)],
                    "last_name": f"{LAST[i // len(FIRST)]} [DEMO]",
                    "email": email,
                    "reference": marker,
                    "remarks": DEMO,
                    "current_company": "[DEMO] Sample Engineering",
                    "experience_years": 2 + i % 8,
                    "reviewed": True,
                    "submit": submit,
                    "draft_job": vacancies[i % len(vacancies)],
                    "education": [],
                    "experience": [],
                    "skills": [],
                    "languages": [],
                },
            )
            if submit:
                _advance(actor, candidate.applications.get(), i, kind, panel, slots)
        return f"Created. {summary}"
