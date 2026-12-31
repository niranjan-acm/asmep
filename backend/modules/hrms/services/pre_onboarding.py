"""Reserve an opening and prepare an employee without activating employment."""

import re

from django.db import IntegrityError, OperationalError, connection, transaction
from django.db.models import F, Q
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Applicant,
    Candidate,
    Employee,
    JobPosting,
    OfferLetterHistory,
    OnboardingCase,
    OnboardingHistory,
)
from modules.hrms.selectors import pre_onboarding as queries
from modules.hrms.selectors.offer import signed_offer
from modules.hrms.services import employee_code as codes
from modules.hrms.services import employee_service, recruitment_service


def _lock(actor, application):
    jobs = JobPosting.objects.filter(applicants__pk=application, applicants__tenant_id=actor.tenant_id)
    # SQLite ignores SELECT FOR UPDATE. Acquire the write lock before counting.
    if connection.vendor == "sqlite":
        jobs.update(openings=F("openings"))
    job = jobs.select_for_update().first()
    app = Applicant.objects.select_for_update().filter(pk=application, job=job).first()
    if not job or not app:
        raise DomainError("Application unavailable.")
    app.job = job
    return app


def _audit(actor, obj, action):
    record_audit(actor=actor, entity_type=obj._meta.label, entity_id=obj.pk, action=action)


def _record(actor, case, app, reason=""):
    app.save(update_fields=["status", "employee", "updated_at"])
    recruitment_service.history(actor, app, case.status, reason)
    _audit(actor, app, "move")
    _audit(actor, case, "create" if case.status == "initiated" else "update")
    item = OnboardingHistory.objects.create(case=case, actor_id=actor.pk, event=case.status, reason=reason)
    _audit(actor, item, "create")
    event = OfferLetterHistory.objects.create(
        offer=case.offer, event="onboarding_" + case.status, created_by=actor, updated_by=actor
    )
    _audit(actor, event, "create")


def _identity(app, candidate):
    names = app.full_name.strip().split(" ", 1)
    result = dict(
        first_name=names[0], last_name=names[1] if len(names) > 1 else "", personal_email=app.email, phone=app.phone
    )
    if candidate:
        if not candidate.submitted or (candidate.email and candidate.email.casefold() != app.email.casefold()):
            raise DomainError("Review the candidate and accepted email before conversion.")
        result.update(
            first_name=candidate.first_name,
            middle_name=candidate.middle_name,
            last_name=candidate.last_name,
            date_of_birth=candidate.birth_date,
            phone=candidate.phone or app.phone,
            gender=candidate.gender.lower() if candidate.gender.lower() in Employee.Gender.values else "",
            address=", ".join(filter(None, [candidate.address, candidate.city, candidate.state, candidate.pin_code])),
        )
    if not result["first_name"] or any(
        len(result.get(field, "")) > 100 for field in ("first_name", "last_name", "middle_name")
    ):
        raise DomainError("Review the employee name before conversion.")
    return result


def _transfer(actor, employee, candidate):
    from modules.hrms import models as records

    pending = []

    def copy(model, source, **fields):
        values = {"employee": employee, "source_ref": f"candidate-{source.pk}", **fields}
        for field in ("created_by", "updated_by"):
            if hasattr(model, field):
                values[field + "_id"] = actor.pk
        _audit(actor, model.objects.create(**values), "create")

    def valid(master):
        return master.tenant_id == actor.tenant_id and master.is_active

    for item in candidate.education.filter(revision=candidate.revision).select_related("qualification"):
        if valid(item.qualification) and item.institute:
            copy(
                records.EmployeeQualification,
                item,
                qualification=item.qualification,
                institute_name=item.institute,
                to_year=item.passing_year,
            )
        else:
            pending.append("education")
    for item in candidate.experience.filter(revision=candidate.revision):
        if (
            item.started_on
            and item.position
            and len(item.position) <= 150
            and (not item.ended_on or item.ended_on >= item.started_on)
        ):
            copy(
                records.EmployeeExperience,
                item,
                organization_name=item.employer,
                designation=item.position,
                from_date=item.started_on,
                to_date=item.ended_on,
            )
        else:
            pending.append("experience")
    for source, field, model in (
        (candidate.skills, "skill", records.EmployeeSkill),
        (candidate.languages, "language", records.EmployeeLanguage),
    ):
        seen = set()
        for item in source.filter(revision=candidate.revision).select_related(field):
            value = getattr(item, field)
            if not valid(value):
                pending.append(field)
            elif value.pk not in seen:
                copy(model, item, **{field: value})
                seen.add(value.pk)
    return "Review incomplete or inactive entries in " + ", ".join(sorted(set(pending))) if pending else ""


def start(*, actor, application, joining, offer=None, employee_code="", manager=None):
    queries.require(actor, "start")
    manual = employee_code.strip().upper()
    if manual:
        queries.require(actor, "approve")
        if not re.fullmatch(r"[A-Z0-9_-]{1,32}", manual):
            raise DomainError("Invalid employee code.")
    try:
        with transaction.atomic():
            app = _lock(actor, application)
            job = app.job
            recruitment_service._require_opening(job)
            letter = signed_offer(app, offer)
            if not joining or not letter.offer_date <= joining <= letter.joining:
                raise DomainError("Expected joining must be within the accepted offer dates.")
            candidate = None
            if app.candidate_id:
                candidate = Candidate.objects.select_for_update().filter(pk=app.candidate_id).first()
                if (
                    not candidate
                    or OnboardingCase.objects.filter(candidate=candidate)
                    .exclude(status__in=["cancelled", "no_show"])
                    .exists()
                ):
                    raise DomainError("Candidate unavailable or already converted.")
            manager_row = None
            if manager:
                manager_row = queries.managers(job.company_id).filter(pk=manager).first()
                if not manager_row:
                    raise DomainError("Choose an active manager in the same company.")
            identity = _identity(app, candidate)
            # Serialize first-time allocations across different vacancies too.
            tenant = actor.tenant
            type(tenant).objects.select_for_update().get(pk=tenant.pk)
            if (
                Employee.objects.filter(
                    Q(personal_email__iexact=app.email) | Q(work_email__iexact=app.email), is_deleted=False
                )
                .exclude(status="not_joined")
                .exists()
            ):
                raise DomainError("Review the existing employee with this email before conversion.")
            claim = codes.reserve(actor=actor, code=manual or None)
            organization = {
                key: getattr(job, key)
                for key in (
                    "company",
                    "branch",
                    "department",
                    "designation",
                    "location",
                    "grade",
                    "employment_type_master",
                    "employment_type",
                )
            }
            employee = employee_service.create_employee(
                actor=actor,
                **organization,
                **identity,
                employee_code=claim.code,
                onboarding_reservation=claim,
                reports_to=manager_row,
                profile_status="draft",
                status="pre_onboarding",
                date_of_joining=joining,
            )
            case = OnboardingCase.objects.create(
                application=app,
                employee=employee,
                offer=letter,
                proposal=letter.proposal,
                reservation=claim,
                expected_joining=joining,
                candidate=candidate,
                candidate_revision=candidate.revision if candidate else None,
            )
            app.employee = employee
            app.status = Applicant.Status.ONBOARDING
            note = _transfer(actor, employee, candidate) if candidate else ""
            _record(actor, case, app, note)
            return case
    except IntegrityError as error:
        raise DomainError("Conversion conflict. Refresh the application and code.") from error
    except OperationalError as error:
        if connection.vendor == "sqlite" and "locked" in str(error).lower():
            raise DomainError("Another change is in progress. Refresh and retry.") from error
        raise


@transaction.atomic
def end(*, actor, pk, status, reason):
    queries.require(actor, "approve")
    reason = reason.strip()
    if status not in ("cancelled", "no_show") or not reason or len(reason) > 500:
        raise DomainError("Choose a valid action and enter a reason.")
    application = queries.cases(actor).filter(pk=pk).values_list("application_id", flat=True).first()
    if not application:
        raise DomainError("Onboarding case unavailable.")
    app = _lock(actor, application)
    case = OnboardingCase.objects.select_for_update().get(pk=pk, application=app)
    if case.status != "initiated" or app.status != "onboarding" or case.employee_id != app.employee_id:
        raise DomainError("Only a pending reservation can be released.")
    if status == "no_show" and timezone.localdate() < case.expected_joining:
        raise DomainError("The expected joining date has not arrived.")
    employee = Employee.objects.select_for_update().get(pk=case.employee_id)
    from modules.hrms.selectors.onboarding_review import state

    if employee.user_id or employee.status != "pre_onboarding" or state(case).joined_on:
        raise DomainError("Review employee access before releasing the reservation.")
    from modules.hrms.services.onboarding_invitation import revoke_current

    revoke_current(actor=actor, case=case)
    employee.status = "not_joined"
    employee.save(update_fields=["status", "updated_at"])
    _audit(actor, employee, "update")
    case.status = status
    case.save(update_fields=["status", "updated_at"])
    app.status = Applicant.Status.WITHDRAWN
    _record(actor, case, app, reason)
    return case
