from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.access import interview_employee
from modules.hrms.models import (
    Applicant,
    Candidate,
    Employee,
    InterviewFeedback,
    InterviewInvitation,
    InterviewPanel,
    InterviewRound,
    InterviewSchedule,
    JobPosting,
)
from modules.hrms.services import recruitment_service as recruitment

A = Applicant.Status


def _audit(actor, obj, action):
    record_audit(actor=actor, entity_type=obj._meta.label, entity_id=obj.pk, action=action)


def _lock(actor, application):
    recruitment._authorize(actor)
    job = JobPosting.objects.select_for_update().get(pk=application.job_id)
    return Applicant.objects.select_for_update().get(job=job, pk=application.pk), job


def _pending(schedule):
    current = InterviewSchedule.objects.select_for_update().get(pk=schedule.pk)
    if current.status != "scheduled":
        raise DomainError("This interview is no longer scheduled.")
    return current


def _invite(actor, schedule, attempt=1):
    app = schedule.round.application
    message = (
        f"Hello {app.full_name}, your interview for {app.job.title} "
        f"(round {schedule.round.number}, {schedule.round.kind.type_name}) is scheduled for "
        f"{schedule.starts_at.isoformat()} to {schedule.ends_at.isoformat()}. "
        f"{schedule.mode.title()}: {schedule.venue}. {schedule.instructions}"
    )
    invitation = InterviewInvitation.objects.create(schedule=schedule, attempt=attempt, message=message)
    _audit(actor, invitation, "create")


@transaction.atomic
def schedule_interview(*, actor, application, data, previous=None):
    # Application submission locks the candidate before the vacancy as well.
    if application.candidate_id:
        recruitment._authorize(actor)
        Candidate.objects.select_for_update().get(pk=application.candidate_id)
    app, job = _lock(actor, application)
    recruitment._require_opening(job)
    if app.status not in (A.SHORTLISTED, A.INTERVIEW):
        raise DomainError("Shortlist the application before scheduling.")
    starts = data["starts_at"]
    minutes = data["duration"]
    if not 10 <= minutes <= 480 or timezone.is_naive(starts) or starts <= timezone.now():
        raise DomainError("Choose a future time and a duration of 10 to 480 minutes.")
    if data["mode"] not in ("online", "offline", "telephone") or not data["venue"].strip():
        raise DomainError("Provide the interview mode and meeting details.")
    if data["mode"] == "online":
        try:
            URLValidator(schemes=["https"])(data["venue"])
        except ValidationError as exc:
            raise DomainError("Enter an HTTPS meeting URL.") from exc
    ends = starts + timedelta(minutes=minutes)
    kind = data["kind"]
    if kind.tenant_id != actor.tenant_id or not kind.is_active:
        raise DomainError("Select an active interview type.")
    panel = data["panel"]
    people = {member.pk for member in panel}
    if not people or len(people) != len(panel):
        raise DomainError("Choose distinct panel members.")
    staff = people | {data["coordinator"].pk}
    locked = (
        Employee.objects.select_for_update()
        .filter(pk__in=staff, company=job.company, is_deleted=False, user__is_active=True)
        .exclude(status__in=("resigned", "terminated"))
        .order_by("pk")
    )
    if len(list(locked)) != len(staff):
        raise DomainError("Choose employees with active logins in this company.")
    revision = 1
    if previous:
        old = _pending(previous)
        if old.round.application_id != app.pk or old.round.kind_id != kind.pk:
            raise DomainError("Keep the same application and interview type when rescheduling.")
        if old.panel.filter(feedback__isnull=False).exists() or not data.get("reason", "").strip():
            raise DomainError("Rescheduling requires a reason and no submitted feedback.")
        _retire(actor, old, "rescheduled")
        interview = old.round
        revision = old.revision + 1
    else:
        if app.rounds.filter(schedules__status="scheduled").exists():
            raise DomainError("Finish the current interview before adding another round.")
        interview = InterviewRound.objects.create(application=app, number=app.rounds.count() + 1, kind=kind)
        _audit(actor, interview, "create")
    overlap = InterviewSchedule.objects.filter(status="scheduled", starts_at__lt=ends, ends_at__gt=starts)
    if app.candidate_id and overlap.filter(round__application__candidate_id=app.candidate_id).exists():
        raise DomainError("The candidate has another interview at this time.")
    if overlap.filter(panel__employee_id__in=people).exists():
        raise DomainError("A panel member has another interview at this time.")
    schedule = InterviewSchedule.objects.create(
        round=interview,
        starts_at=starts,
        ends_at=ends,
        revision=revision,
        coordinator=data["coordinator"],
        mode=data["mode"],
        venue=data["venue"],
        instructions=data.get("instructions", ""),
    )
    _audit(actor, schedule, "create")
    for member in panel:
        link = InterviewPanel.objects.create(schedule=schedule, employee=member)
        _audit(actor, link, "create")
    _invite(actor, schedule)
    if app.status != A.INTERVIEW:
        app.status = A.INTERVIEW
        app.save(update_fields=["status", "updated_at"])
        _audit(actor, app, "move")
    event = "rescheduled" if previous else "scheduled"
    recruitment.history(actor, app, f"Round {interview.number} {event}", data.get("reason", ""))
    return schedule


def _retire(actor, schedule, status):
    schedule.status = status
    schedule.save(update_fields=["status", "updated_at"])
    _audit(actor, schedule, status)
    for invitation in schedule.invitations.filter(status="pending"):
        invitation.status = "void"
        invitation.save(update_fields=["status", "updated_at"])
        _audit(actor, invitation, "void")


@transaction.atomic
def cancel(*, actor, schedule, reason):
    app, _ = _lock(actor, schedule.round.application)
    current = _pending(schedule)
    if not reason.strip():
        raise DomainError("Enter a cancellation reason.")
    _retire(actor, current, "cancelled")
    recruitment.history(actor, app, f"Round {current.round.number} cancelled", reason)
    return current


@transaction.atomic
def submit_feedback(*, actor, schedule, data):
    employee = interview_employee(actor)
    if not employee:
        raise DomainError("Employee access required.")
    app = Applicant.objects.select_for_update().get(pk=schedule.round.application_id)
    current = _pending(schedule)
    member = current.panel.filter(employee=employee).first()
    if not member or employee.company_id != app.job.company_id or app.status != A.INTERVIEW:
        raise DomainError("Interview unavailable.")
    if current.starts_at > timezone.now():
        raise DomainError("Feedback opens when the interview starts.")
    if InterviewFeedback.objects.filter(member=member).exists():
        raise DomainError("Feedback already submitted.")
    if data["recommendation"] not in ("select", "reject", "hold", "next_round") or not data["remarks"].strip():
        raise DomainError("Provide a recommendation and feedback remarks.")
    for key in ("technical", "communication", "experience", "problem_solving", "overall"):
        if not 1 <= data[key] <= 5:
            raise DomainError("Ratings must be between 1 and 5.")
    feedback = InterviewFeedback.objects.create(member=member, **data)
    _audit(actor, feedback, "create")
    recruitment.history(actor, app, f"Round {current.round.number} feedback")
    if not current.panel.filter(feedback__isnull=True).exists():
        _retire(actor, current, "completed")
        recruitment.history(actor, app, f"Round {current.round.number} completed")
    return feedback


@transaction.atomic
def delivery(*, actor, schedule, attempt, status):
    _lock(actor, schedule.round.application)
    current = _pending(schedule)
    invitation = current.invitations.order_by("-attempt").first()
    if not invitation or invitation.attempt != attempt:
        raise DomainError("Refresh the invitation before updating.")
    if status == "retry" and invitation.status == "failed":
        _invite(actor, current, attempt + 1)
    elif status in ("sent", "failed") and invitation.status == "pending":
        invitation.status = status
        invitation.save(update_fields=["status", "updated_at"])
        _audit(actor, invitation, status)
    else:
        raise DomainError("This invitation has already been processed.")
    recruitment.history(actor, current.round.application, f"Invitation {status}")
