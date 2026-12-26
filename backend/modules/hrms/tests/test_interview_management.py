from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection, connections
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, InterviewSchedule, InterviewType, JobPosting
from modules.hrms.services import interview_service as service
from modules.hrms.services.recruitment_service import move_applicant

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup(world):
    with tenant_context(world.tenant.pk):
        job = JobPosting.objects.create(title="Designer", company=world.company, status="open")
        app = Applicant.objects.create(job=job, full_name="Test", email="a@example.org", status="shortlisted")
        data = {
            "kind": InterviewType.objects.create(type_name="Technical", type_code="TECH5"),
            "starts_at": timezone.now() + timedelta(days=1),
            "duration": 45,
            "panel": [world.emp, world.mgr],
            "coordinator": world.hr,
            "mode": "offline",
            "venue": "Room 2",
        }
        yield app, data


def test_overlap_reschedule_and_cancel(world, setup):
    app, data = setup
    slot = service.schedule_interview(actor=world.admin, application=app, data=data)
    other = Applicant.objects.create(job=app.job, full_name="Other", email="b@example.org", status="shortlisted")
    with pytest.raises(DomainError):
        service.schedule_interview(actor=world.admin, application=other, data=data)
    assert not other.rounds.exists()
    data.update(starts_at=data["starts_at"] + timedelta(hours=2), reason="Time changed")
    updated = service.schedule_interview(actor=world.admin, application=app, data=data, previous=slot)
    slot.refresh_from_db()
    assert updated.round_id == slot.round_id and updated.revision == 2
    assert slot.status == "rescheduled" and slot.invitations.get().status == "void"
    with pytest.raises(DomainError):
        service.cancel(actor=world.admin, schedule=slot, reason="Stale")
    service.cancel(actor=world.admin, schedule=updated, reason="Unavailable")
    again = service.schedule_interview(actor=world.admin, application=app, data=data)
    assert again.round.number == 2


@pytest.mark.parametrize("change", ["duplicate", "inactive", "past", "unauthorized", "closed"])
def test_invalid_schedule(world, setup, change):
    app, data = setup
    actor = world.admin
    if change == "duplicate":
        data["panel"] = [world.emp, world.emp]
    elif change == "inactive":
        data["kind"].is_active = False
    elif change == "past":
        data["starts_at"] = timezone.now() - timedelta(hours=1)
    elif change == "unauthorized":
        actor = world.emp.user
    else:
        app.job.status = "closed"
        app.job.save()
    with pytest.raises(DomainError):
        service.schedule_interview(actor=actor, application=app, data=data)
    assert not InterviewSchedule.objects.exists()


def test_feedback_and_selection(world, setup, monkeypatch):
    app, data = setup
    slot = service.schedule_interview(actor=world.admin, application=app, data=data)
    ratings = dict(technical=4, communication=4, experience=3, problem_solving=3, overall=4)
    ratings.update(recommendation="select", remarks="Good")
    with pytest.raises(DomainError):
        service.submit_feedback(actor=world.emp.user, schedule=slot, data=ratings)
    monkeypatch.setattr(timezone, "now", lambda: data["starts_at"] + timedelta(minutes=5))
    service.submit_feedback(actor=world.emp.user, schedule=slot, data=ratings)
    with pytest.raises(DomainError):
        service.submit_feedback(actor=world.emp.user, schedule=slot, data=ratings)
    with pytest.raises(DomainError):
        move_applicant(actor=world.admin, applicant=app, status="selected")
    service.submit_feedback(actor=world.mgr.user, schedule=slot, data=ratings)
    slot.refresh_from_db()
    assert slot.status == "completed"
    selected = move_applicant(actor=world.admin, applicant=app, status="selected")
    assert selected.status == "selected" and not selected.employee_id


def test_hold_and_withdraw(world, setup):
    app, _ = setup
    move_applicant(actor=world.admin, applicant=app, status="hold", reason="Awaiting response")
    with pytest.raises(DomainError):
        move_applicant(actor=world.admin, applicant=app, status="selected", reason="Bypass")
    move_applicant(actor=world.admin, applicant=app, status="shortlisted")
    move_applicant(actor=world.admin, applicant=app, status="withdrawn", reason="Requested")
    with pytest.raises(DomainError):
        move_applicant(actor=world.admin, applicant=app, status="selected", reason="Bypass")


@pytest.mark.django_db(transaction=True)
def test_simultaneous_bookings_on_different_vacancies(world, setup):
    if connection.vendor != "postgresql":
        pytest.skip("Requires PostgreSQL row locks")
    app, data = setup
    second_job = JobPosting.objects.create(company=world.company, status="open", title="Other")
    other = Applicant.objects.create(job=second_job, email="other@example.org", full_name="Other", status="shortlisted")
    barrier = Barrier(2, timeout=10)

    def book(application):
        close_old_connections()
        try:
            with tenant_context(world.tenant.pk):
                barrier.wait()
                service.schedule_interview(actor=world.admin, application=application, data=data)
                return True
        except DomainError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(book, (app, other))) == [False, True]
    assert InterviewSchedule.objects.count() == 1
