from django.db import IntegrityError, transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import Applicant, Employee, JobPosting
from modules.hrms.services import employee_service

A = Applicant.Status
# Pipeline order. HIRED only through hire_applicant(); REJECTED allowed from any open stage.
PIPELINE = [A.APPLIED, A.SCREENING, A.INTERVIEW, A.OFFERED]


@transaction.atomic
def open_job(*, actor, job: JobPosting) -> JobPosting:
    if job.status == JobPosting.Status.OPEN:
        raise DomainError("This job is already open.")
    if job.openings < 1:
        raise DomainError("A job needs at least one opening.")
    job.status, job.opened_at = JobPosting.Status.OPEN, timezone.now()
    job.save(update_fields=["status", "opened_at", "updated_at"])
    record_audit(action="open", entity_type="hrms.JobPosting", entity_id=job.id, actor=actor)
    return job


@transaction.atomic
def close_job(*, actor, job: JobPosting) -> JobPosting:
    job.status = JobPosting.Status.CLOSED
    job.save(update_fields=["status", "updated_at"])
    record_audit(action="close", entity_type="hrms.JobPosting", entity_id=job.id, actor=actor)
    return job


@transaction.atomic
def add_applicant(*, actor, job: JobPosting, **data) -> Applicant:
    if job.status != JobPosting.Status.OPEN:
        raise DomainError("Applicants can only be added to an open job.")
    try:
        with transaction.atomic():
            applicant = Applicant.objects.create(job=job, **data)
    except IntegrityError as exc:
        raise DomainError("This email has already applied to this job.") from exc
    record_audit(action="create", entity_type="hrms.Applicant", entity_id=applicant.id, actor=actor)
    return applicant


@transaction.atomic
def move_applicant(*, actor, applicant: Applicant, status: str) -> Applicant:
    if applicant.status in (A.HIRED, A.REJECTED):
        raise DomainError(f"A {applicant.status} applicant cannot be moved.")
    if status == A.HIRED:
        raise DomainError("Use the hire action to hire an applicant.")
    if status == A.REJECTED:
        pass
    elif status not in PIPELINE or PIPELINE.index(status) <= PIPELINE.index(applicant.status):
        raise DomainError("Applicants can only move forward in the pipeline (or be rejected).")
    old, applicant.status = applicant.status, status
    applicant.save(update_fields=["status", "updated_at"])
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
    applicant = Applicant.objects.select_for_update().select_related("job").get(pk=applicant.pk)
    if applicant.status != A.OFFERED:
        raise DomainError("Only applicants in the 'offered' stage can be hired.")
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
    job = applicant.job
    if Applicant.objects.filter(job=job, status=A.HIRED).count() >= job.openings:
        close_job(actor=actor, job=job)
    record_audit(
        action="hire",
        entity_type="hrms.Applicant",
        entity_id=applicant.id,
        actor=actor,
        changes={"employee": str(employee.id)},
    )
    return employee
