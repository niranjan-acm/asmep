from django.db import IntegrityError, transaction
from django.db.models.functions import Length
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import allowed
from modules.hrms.models import Applicant, ApplicationHistory, Company, Employee, JobPosting, Skill, VacancySkill
from modules.hrms.services import employee_service, resume_parser

A = Applicant.Status
NEXT = {
    A.APPLIED: {A.SCREENING, A.SELECTED},
    A.SCREENING: {A.SHORTLISTED, A.SELECTED},
    A.SHORTLISTED: {A.SELECTED},
    A.INTERVIEW: {A.SELECTED},
    A.SELECTED: set(),
    A.OFFERED: set(),
}


def history(actor, applicant, event, reason=""):
    item = ApplicationHistory.objects.create(
        application=applicant, actor_id=actor.pk, event=event, reason=reason, stage=applicant.status
    )
    record_audit(action="create", entity_type="hrms.ApplicationHistory", entity_id=item.pk, actor=actor)


def _authorize(actor):
    if not actor.tenant_id or actor.tenant_id != get_current_tenant_id() or not allowed(actor, "recruitment.manage"):
        raise DomainError("Recruitment access required.")


def _number(actor):
    # Serialize allocation even when two companies create their first vacancy together.
    tenant = actor.tenant
    type(tenant).objects.select_for_update().get(pk=tenant.pk)
    prefix = f"VAC-{timezone.localdate().year}-"
    last = (
        JobPosting.objects.filter(vacancy_code__startswith=prefix)
        .order_by(Length("vacancy_code").desc(), "-vacancy_code")
        .values_list("vacancy_code", flat=True)
        .first()
    )
    number = int(last[len(prefix) :]) + 1 if last else 1
    return f"{prefix}{number:04d}"


def _filled(job):
    return Applicant.objects.filter(job=job, status=A.HIRED).count()


def _validate(job):
    if not job.company_id or not job.company.is_active or job.company.tenant_id != job.tenant_id:
        raise DomainError("Select an active company.")
    if not job.title.strip() or not 1 <= job.openings <= 32767:
        raise DomainError("Enter a title and between 1 and 32767 openings.")
    if job.visibility not in JobPosting.Visibility.values or job.employment_type not in Employee.EmploymentType.values:
        raise DomainError("Invalid visibility or employment type.")
    if job.closes_on and job.closes_on < timezone.localdate():
        raise DomainError("Choose a closing date today or later.")
    for low, high in ((job.min_experience, job.max_experience), (job.min_annual_ctc, job.max_annual_ctc)):
        if any(value is not None and value < 0 for value in (low, high)):
            raise DomainError("Experience and CTC cannot be negative.")
        if low is not None and high is not None and low > high:
            raise DomainError("Minimum cannot exceed maximum.")
    for ref in (
        job.branch,
        job.department,
        job.designation,
        job.location,
        job.grade,
        job.qualification,
        job.employment_type_master,
    ):
        if ref and (
            ref.tenant_id != job.tenant_id
            or not ref.is_active
            or getattr(ref, "company_id", None) not in (None, job.company_id)
        ):
            raise DomainError("Choose active masters for the vacancy company.")
    if job.location and job.location.branch_id and job.location.branch_id != job.branch_id:
        raise DomainError("Select the branch for this location.")
    manager = job.hiring_manager
    if manager and (
        manager.tenant_id != job.tenant_id
        or manager.company_id != job.company_id
        or manager.is_deleted
        or manager.status in ("resigned", "terminated")
    ):
        raise DomainError("Select an active hiring manager in this company.")


def _audit(job, actor, action, fields):
    record_audit(
        action=action,
        entity_type="hrms.JobPosting",
        entity_id=job.pk,
        actor=actor,
        changes={"fields": sorted(fields)},
    )


def _sync_skills(job, skills):
    wanted = {s.pk for s in skills}
    if len(wanted) != len(skills) or Skill.objects.filter(pk__in=wanted, is_active=True).count() != len(wanted):
        raise DomainError("Select distinct active skills.")
    for link in VacancySkill.objects.filter(vacancy=job):
        active = link.skill_id in wanted
        wanted.discard(link.skill_id)
        if active != link.is_active:
            link.is_active = active
            link.save(update_fields=["is_active", "updated_at"])
    for skill_id in wanted:
        VacancySkill.objects.create(vacancy=job, skill_id=skill_id)


@transaction.atomic
def save_job(*, actor, data, job=None):
    _authorize(actor)
    values = dict(data)
    skills = values.pop("skills", None)
    creating = job is None
    job = JobPosting(tenant_id=actor.tenant_id) if creating else JobPosting.objects.select_for_update().get(pk=job.pk)
    if job.company_id and "company" in values and values["company"] != job.company:
        raise DomainError("The vacancy company cannot change.")
    protected = {"tenant", "tenant_id", "id", "pk", "vacancy_code", "status", "opened_at", "closed_at"}
    if protected.intersection(values):
        raise DomainError("Vacancy identity and status are managed by the system.")
    for key, value in values.items():
        setattr(job, key, value)
    if not job.company_id:
        companies = list(Company.objects.filter(is_active=True)[:2])
        if len(companies) == 1:
            job.company = companies[0]
    _validate(job)
    filled = 0 if creating else _filled(job)
    if job.openings < filled:
        raise DomainError("Openings cannot be lower than the number already hired.")
    if not job.vacancy_code:
        job.vacancy_code = _number(actor)
    if filled == job.openings and job.status == JobPosting.Status.OPEN:
        job.status = JobPosting.Status.CLOSED
        job.closed_at = timezone.now()
        values.update(status=job.status, closed_at=job.closed_at)
    job.save()
    if skills is not None:
        _sync_skills(job, skills)
        values["skills"] = skills
    _audit(job, actor, "create" if creating else "update", values)
    return job


@transaction.atomic
def open_job(*, actor, job: JobPosting) -> JobPosting:
    _authorize(actor)
    job = JobPosting.objects.select_for_update().get(pk=job.pk)
    if job.status == JobPosting.Status.OPEN:
        raise DomainError("This job is already open.")
    _validate(job)
    if job.skill_links.filter(is_active=True, skill__is_active=False).exists():
        raise DomainError("Review inactive skills before opening.")
    if _filled(job) >= job.openings:
        raise DomainError("Increase openings before reopening a filled vacancy.")
    if not job.vacancy_code:
        job.vacancy_code = _number(actor)
    job.status, job.opened_at, job.closed_at = JobPosting.Status.OPEN, timezone.now(), None
    job.save()
    _audit(job, actor, "open", ["status", "opened_at", "closed_at"])
    return job


@transaction.atomic
def close_job(*, actor, job: JobPosting) -> JobPosting:
    _authorize(actor)
    job = JobPosting.objects.select_for_update().get(pk=job.pk)
    if job.status != JobPosting.Status.OPEN:
        raise DomainError("Only open vacancies can be closed.")
    job.status, job.closed_at = JobPosting.Status.CLOSED, timezone.now()
    job.save(update_fields=["status", "closed_at", "updated_at"])
    _audit(job, actor, "close", ["status", "closed_at"])
    return job


def _require_opening(job):
    if job.status != JobPosting.Status.OPEN or _filled(job) >= job.openings:
        raise DomainError("This vacancy is closed or filled.")
    _validate(job)


@transaction.atomic
def add_applicant(*, actor, job: JobPosting, **data) -> Applicant:
    _authorize(actor)
    job = JobPosting.objects.select_for_update().get(pk=job.pk)
    _require_opening(job)
    if data.get("resume"):
        resume_parser.extract(data["resume"])
    if Applicant.objects.filter(job=job, email__iexact=data["email"]).exists():
        raise DomainError("This email has already applied to this job.")
    candidate = data.get("candidate")
    version = data.get("resume_version")
    if candidate and (
        candidate.tenant_id != actor.tenant_id or Applicant.objects.filter(job=job, candidate=candidate).exists()
    ):
        raise DomainError("Candidate unavailable or already applied.")
    if version and (not candidate or version.candidate_id != candidate.pk or version.tenant_id != actor.tenant_id):
        raise DomainError("Invalid resume version.")
    try:
        with transaction.atomic():
            applicant = Applicant.objects.create(job=job, **data)
    except IntegrityError as exc:
        raise DomainError("This email has already applied to this job.") from exc
    record_audit(action="create", entity_type="hrms.Applicant", entity_id=applicant.id, actor=actor)
    history(actor, applicant, "applied")
    return applicant


@transaction.atomic
def move_applicant(*, actor, applicant: Applicant, status: str, reason: str = "") -> Applicant:
    _authorize(actor)
    job = JobPosting.objects.select_for_update().get(pk=applicant.job_id)
    applicant = Applicant.objects.select_for_update().get(pk=applicant.pk, job=job)
    old = applicant.status
    if old == A.OFFERED or status == A.OFFERED:
        raise DomainError("Use Offers to issue, decline or withdraw an offer.")
    reason = reason.strip()
    if old in (A.HIRED, A.REJECTED, A.WITHDRAWN) or old == status:
        raise DomainError("Application cannot move from this stage.")
    if applicant.rounds.filter(schedules__status="scheduled").exists():
        raise DomainError("Complete or cancel the pending interview first.")
    if status in (A.HOLD, A.REJECTED, A.WITHDRAWN):
        if not reason:
            raise DomainError("Enter a decision reason.")
        applicant.held_from = old if status == A.HOLD else ""
    else:
        _require_opening(job)
        if old == A.HOLD and status == applicant.held_from and status in NEXT:
            applicant.held_from = ""
        elif status not in NEXT.get(old, set()):
            raise DomainError("Invalid stage transition.")
        elif status == A.SELECTED and not applicant.rounds.filter(schedules__status="completed").exists():
            if not reason:
                raise DomainError("Enter a reason for skipping the interview.")
    applicant.status = status
    applicant.save(update_fields=["status", "held_from", "updated_at"])
    history(actor, applicant, "move", reason)
    record_audit(
        action="move",
        entity_type="hrms.Applicant",
        entity_id=applicant.id,
        actor=actor,
        changes={"from": old, "to": status},
    )
    return applicant


@transaction.atomic
def hire_applicant(*, actor, applicant: Applicant, **employee_data) -> Employee:
    """Convert an OFFERED applicant into an Employee (onboarding start)."""
    _authorize(actor)
    # All hires and capacity changes take the same lock before checking occupancy.
    job = JobPosting.objects.select_for_update().get(pk=applicant.job_id)
    applicant = Applicant.objects.select_for_update().get(pk=applicant.pk, job=job)
    _require_opening(job)
    if employee_data.get("company") != job.company:
        raise DomainError("Hire into the vacancy company.")
    for key in ("branch", "department", "designation", "location", "grade", "employment_type_master"):
        if getattr(job, key + "_id"):
            employee_data[key] = getattr(job, key)
    if job.employment_type in Employee.EmploymentType.values:
        employee_data.setdefault("employment_type", job.employment_type)
    employee_data["profile_status"] = Employee.ProfileState.DRAFT
    if applicant.status != A.OFFERED:
        raise DomainError("Only applicants in the 'offered' stage can be hired.")
    from modules.hrms.selectors.offer import require_verified

    require_verified(applicant, employee_data.get("date_of_joining"))
    name = applicant.full_name.split(" ", 1)
    employee = employee_service.create_employee(
        actor=actor,
        first_name=name[0],
        last_name=name[1] if len(name) > 1 else "",
        work_email=applicant.email,
        phone=applicant.phone,
        **employee_data,
    )
    applicant.status, applicant.employee = A.HIRED, employee
    applicant.save(update_fields=["status", "employee", "updated_at"])
    history(actor, applicant, "hired")
    if _filled(job) >= job.openings:
        close_job(actor=actor, job=job)
    record_audit(
        action="hire",
        entity_type="hrms.Applicant",
        entity_id=applicant.id,
        actor=actor,
        changes={"employee": str(employee.id)},
    )
    return employee
