from base64 import b64encode
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.engagement_master import CODES, MENUS
from modules.hrms.services.engagement_service import execute

pytestmark = pytest.mark.django_db
PDF = b64encode(b"%PDF-1.4\ntest\n%%EOF").decode()


@pytest.fixture
def call(world, client_for):
    def send(index, op="read", *, user=None, expected=200, **data):
        menu = CODES[index]
        response = client_for(user or world.hr.user).post(
            f"/api/v1/hrms/{MENUS[menu][0]}/",
            dict(menu=menu, op=op, company=str(world.company.pk), payload=data),
            format="json",
        )
        assert response.status_code == expected, response.data
        return response.json()

    return send


@pytest.mark.parametrize("index", range(27))
def test_workspace(index, call, world):
    result = call(index)
    assert result["company"] == str(world.company.pk)
    assert "commands" in result


@pytest.mark.parametrize("index", range(5))
def test_master_lifecycle(index, call, world):
    values = dict(ceiling="20000", month="4", minimum="3") if index == 4 else {}
    effective = str(today(world.company))
    call(index, "create", title="New", code="A", effective=effective, **values)
    item = call(index)["rows"][0]
    call(index, "edit", id=item["id"], title="Updated", effective=effective, **values)
    call(index, "deactivate", id=item["id"])
    assert not call(index)["rows"][0]["active"]
    assert len(call(index, "history", id=item["id"])["history"]) == 3


@pytest.fixture
def approved(world, call):
    day = today(world.company)
    start = day.replace(day=1)
    for index in (0, 1, 2, 4):
        call(
            index,
            "create",
            title="Setup",
            code="X",
            effective=str(day),
            month=str(start.month),
            ceiling="2000",
            minimum="3",
        )
    call(
        6,
        "create",
        policy=call(4)["rows"][0]["id"],
        code="Year",
        start=str(start),
        headcount="10",
        payroll="100000",
        rate="1",
        base="0",
        reserve="5",
    )
    budget = call(6)["rows"][0]
    assert budget["total"] == "1050.00"
    call(
        6,
        "line",
        id=budget["id"],
        category=call(0)["rows"][0]["id"],
        title="Event",
        quantity="1",
        price="100",
        frequency="1",
        basis="employee",
    )
    line = call(7)["rows"][0]
    call(7, "allocate", id=line["id"], months="1000" + ",0" * 11)
    call(6, "submit", id=budget["id"])
    call(8, "review", id=budget["id"], expected=403)
    call(8, "review", id=budget["id"], user=world.admin)
    call(8, "approve", id=budget["id"], user=world.admin)
    return budget, line


def test_revision_keeps_previous_version(approved, call):
    budget, _ = approved
    call(9, "revise", id=budget["id"], note="New estimates")
    assert {row["status"] for row in call(6)["rows"]} == {"active", "draft"}
    assert len(call(7)["rows"]) == 2


@pytest.fixture
def event(approved, call, world):
    _, line = approved
    start = timezone.now().astimezone(ZoneInfo(world.company.timezone)).replace(tzinfo=None) + timedelta(days=3)
    call(
        10,
        "create",
        code="Day",
        title="Team day",
        details="Workshop",
        line=line["id"],
        kind=call(1)["rows"][0]["id"],
        start_time=start.isoformat(),
        end_time=(start + timedelta(hours=1)).isoformat(),
        deadline=(start - timedelta(hours=1)).isoformat(),
        organizer=str(world.mgr.pk),
        capacity="1",
        venue="Hall",
        scope="company",
        estimate="500",
    )
    key = call(10)["rows"][0]["id"]
    call(10, "approve", id=key, user=world.admin)
    call(10, "publish", id=key)
    return key


def test_registration_and_capacity(event, call, world):
    call(13, "register", id=event, user=world.emp.user)
    with tenant_context(world.tenant.pk):
        for employee in (world.emp, world.emp2):
            with pytest.raises(DomainError):
                execute(
                    actor=employee.user,
                    menu=CODES[13],
                    resource="engagement-registrations",
                    op="register",
                    company=world.company.pk,
                    payload={"id": event},
                )
    call(13, "cancel", id=event, user=world.emp.user)
    call(13, "register", id=event, user=world.emp2.user)
    assert len(call(14, user=world.mgr.user)["rows"]) == 1
    assert not call(14, user=world.other_mgr.user)["rows"]


def test_invoice_and_limits(event, call, world):
    day = str(today(world.company))
    invoice = dict(
        event=event,
        expense_category=call(2)["rows"][0]["id"],
        code="INV",
        vendor="Supplier",
        invoice="001",
        incurred=day,
        billed=day,
        amount="1500",
        pdf=PDF,
    )
    call(16, "submit", user=world.mgr.user, **invoice)
    key = call(17)["rows"][0]["id"]
    assert not call(16, user=world.emp.user)["rows"]
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        execute(
            actor=world.hr.user,
            menu=CODES[17],
            resource="engagement-expense-approvals",
            op="approve",
            company=world.company.pk,
            payload={"id": key, "approved": "1500"},
        )
    call(17, "approve", id=key, approved="750")
    call(17, "pay", id=key, payment="PAY", paid=day)
    assert call(18)["rows"][0]["actual"] == "750.00"


def test_announcement_receipt(world, call):
    day = str(today(world.company))
    call(19, "create", title="Circular", details="Read", start=day, end=day, scope="company", pdf=PDF)
    key = call(19)["rows"][0]["id"]
    call(19, "publish", id=key)
    for _ in range(2):
        call(19, "read_notice", id=key, user=world.emp.user)
    assert call(19)["rows"][0]["pending_readers"] == 5


def test_private_celebrations(world, call):
    assert call(20, user=world.emp.user)["rows"] == []
    call(20, "preferences", user=world.emp.user, birthday="No", anniversary="Yes")
    item = call(20, user=world.mgr.user)["rows"][0]
    assert "date_of_birth" not in item and item["kind"] == "Work anniversary"


def test_anonymous_results(world, call):
    day = str(today(world.company))
    call(23, "create", title="Survey", scope="company", anonymous="Yes", start=day, end=day)
    key = call(23)["rows"][0]["id"]
    call(23, "question", id=key, question_title="Rate", question_type="rating")
    call(23, "publish", id=key)
    question = call(23)["rows"][0]["questions"][0]["id"]
    for employee in (world.emp, world.mgr, world.emp2, world.other_mgr, world.outsider):
        call(23, "respond", user=employee.user, id=key, answers={question: "4"})
    call(23, "close", id=key)
    assert call(23, "results", id=key)["results"][0]["counts"] == {"4": 5}
    with tenant_context(world.tenant.pk):
        assert not m.EngagementSurveyResponse.objects.exclude(employee=None).exclude(answers="").exists()


def test_suggestions_and_welfare(world, call):
    day = str(today(world.company))
    call(24, "suggest", user=world.emp.user, title="Idea", details="Private", anonymous="Yes")
    assert not call(24, user=world.emp.user)["rows"]
    assert call(24)["rows"][0]["employee"] == "Anonymous"
    call(25, "create", scope="company", title="Benefit", details="Support", start=day, end=day)
    call(25, "request", id=call(25)["rows"][0]["id"], user=world.emp.user, details="Private")
    assert len(call(25, user=world.emp2.user)["rows"]) == 1
    assert len(call(25)["rows"]) == 2


def test_recognition_and_moderation(world, call):
    call(22, "appreciate", user=world.emp.user, employee=str(world.emp2.pk), details="Thank you")
    assert not call(22, user=world.mgr.user)["rows"]
    key = call(22)["rows"][0]["id"]
    call(22, "approve", id=key)
    assert call(22, user=world.mgr.user)["rows"][0]["status"] == "approved"


def test_export_catalogue(call):
    rows = call(26)["rows"]
    assert len(rows) == 15
    for row in rows:
        assert call(26, "export", report=row["title"], format="Excel")["filename"] == "engagement.xlsx"


def test_event_cancellation_releases_commitment(event, call, world):
    call(13, "register", id=event, user=world.emp.user)
    assert call(18)["rows"][0]["available"] == "500.00"
    call(10, "cancel", id=event, note="Rescheduled")
    assert not call(14)["rows"]
    assert call(18)["rows"][0]["available"] == "1000.00"


def test_event_attendance_and_feedback(event, call, world, monkeypatch):
    call(13, "register", id=event, user=world.emp.user)
    key = call(14)["rows"][0]["id"]
    with tenant_context(world.tenant.pk):
        after = m.EngagementEvent.objects.get(pk=event).end + timedelta(minutes=5)
    monkeypatch.setattr("modules.hrms.services.engagement_event.timezone.now", lambda: after)
    call(14, "present", id=key, user=world.mgr.user)
    call(15, "feedback", id=key, score="5", feedback="Helpful", user=world.emp.user)
    assert call(15, user=world.emp.user)["rows"][0]["score"] == 5
    assert not call(15, user=world.emp2.user)["rows"]


def test_reward_evidence_is_private(world, call):
    call(3, "create", code="R", title="Award", effective=str(today(world.company)))
    call(
        21,
        "nominate",
        employee=str(world.emp.pk),
        reward=call(3)["rows"][0]["id"],
        details="Contribution",
        pdf=PDF,
        user=world.mgr.user,
    )
    key = call(21)["rows"][0]["id"]
    call(21, "review", id=key)
    call(21, "approve", id=key, user=world.admin)
    assert call(21, "download", id=key)["data"] == PDF
    call(21, "download", id=key, user=world.emp2.user, expected=403)
    assert "attachment" not in call(21, user=world.emp2.user)["rows"][0]


def test_small_survey_results_hidden(world, call):
    day = str(today(world.company))
    call(23, "create", title="Poll", scope="company", anonymous="Yes", start=day, end=day)
    key = call(23)["rows"][0]["id"]
    call(23, "question", id=key, question_title="Join?", question_type="yes_no")
    call(23, "publish", id=key)
    question = call(23)["rows"][0]["questions"][0]["id"]
    call(23, "respond", id=key, user=world.emp.user, answers={question: "Yes"})
    call(23, "close", id=key)
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        execute(
            actor=world.hr.user,
            menu=CODES[23],
            resource="engagement-surveys",
            op="results",
            company=world.company.pk,
            payload={"id": key},
        )
