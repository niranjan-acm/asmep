from base64 import b64encode
from datetime import timedelta

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.compliance_master import MENUS

pytestmark = pytest.mark.django_db
PDF = b64encode(b"%PDF-1.4\ntest\n%%EOF").decode()


def command(world, client_for, user, menu, op="read", *, expected=200, **payload):
    response = client_for(user).post(
        f"/api/v1/hrms/{MENUS[menu]}/",
        {"menu": menu, "op": op, "company": str(world.company.pk), "payload": payload},
        format="json",
    )
    assert response.status_code == expected, response.data
    return response.json()


@pytest.mark.parametrize("menu", list(MENUS))
def test_workspaces(world, client_for, menu):
    assert command(world, client_for, world.hr.user, menu)["company"] == str(world.company.pk)


def test_policy_release_and_receipt(world, client_for):
    day = str(today(world.company))

    def call(menu, op="read", **data):
        return command(world, client_for, world.hr.user, menu, op, **data)

    ids = []
    for name in ["policy-category-master", "policy-type-master"]:
        call(name, "create", code="staff", title="Staff", effective=day)
        ids.append(call(name)["rows"][0]["id"])
    call("company-policies", "create", title="Handbook", category=ids[0], kind=ids[1])
    policy = call("company-policies")["rows"][0]["id"]
    call("policy-versions", "version", policy=policy, effective=day, pdf=PDF)
    version = call("policy-versions")["rows"][0]["id"]
    call("policy-approval", "approve", id=version, expected=403)
    command(world, client_for, world.admin, "policy-approval", "approve", id=version)
    call("policy-publishing", "publish", id=version)
    for _ in range(2):
        call("policy-assignment", "assign", version=version, scope="company", days="10")
    assert len(call("acknowledgements")["rows"]) == 6
    mine = command(world, client_for, world.emp.user, "my-policies")["rows"][0]
    assert command(world, client_for, world.emp.user, "my-policies", "open", id=mine["id"])["data"] == PDF
    for _ in range(2):
        command(world, client_for, world.emp.user, "my-policies", "acknowledge", id=mine["id"], digest=mine["digest"])
    with tenant_context(world.tenant.pk):
        assert m.ComplianceEvent.objects.filter(action="acknowledge").count() == 1


def test_committee_access_revocation(world, client_for):
    day = today(world.company)
    hr = world.hr.user
    menu = "confidential-posh-workflow"
    committee = "committee-management"
    command(world, client_for, hr, "committee-master", "create", code="ic", title="Committee", effective=str(day))
    key = command(world, client_for, hr, "committee-master")["rows"][0]["id"]
    command(
        world,
        client_for,
        hr,
        committee,
        "propose",
        committee=key,
        employee=str(world.mgr.pk),
        start=str(day),
        end=str(day + timedelta(days=15)),
        role="chair",
    )
    member = command(world, client_for, hr, committee)["rows"][0]["id"]
    command(world, client_for, world.admin, committee, "approve", id=member)
    command(
        world,
        client_for,
        world.emp.user,
        menu,
        "file",
        committee=key,
        respondent=world.emp2.employee_code,
        note="private",
    )
    for user in (hr, world.emp2.user, world.other_mgr.user):
        assert command(world, client_for, user, menu)["rows"] == []
    own = command(world, client_for, world.emp.user, menu)["rows"][0]
    assert "details" not in own
    command(world, client_for, world.emp.user, menu, "evidence", id=own["id"], pdf=PDF)
    view = command(world, client_for, world.mgr.user, menu)
    assert view["rows"][0]["details"] == "private"
    evidence = view["choices"]["evidence:" + own["id"]][0][0]
    command(world, client_for, hr, committee, "revoke", id=member)
    assert command(world, client_for, world.mgr.user, menu)["rows"] == []
    with tenant_context(world.tenant.pk):
        assert "private" not in m.ConfidentialCase.objects.get().details
        assert bytes(m.ConfidentialEvidence.objects.get(pk=evidence).content) != b"%PDF-1.4\ntest\n%%EOF"


def test_grievance_separation(world, client_for):
    category = "grievance-category-master"
    menu = "employee-grievance"
    hr = world.hr.user
    command(world, client_for, hr, category, "create", code="work", title="Work", effective=str(today(world.company)))
    key = command(world, client_for, hr, category)["rows"][0]["id"]
    command(world, client_for, world.emp.user, menu, "file", category=key, note="Please review")
    assert not command(world, client_for, world.emp2.user, menu)["rows"]
    item = command(world, client_for, world.emp.user, menu)["rows"][0]["id"]
    command(world, client_for, hr, "grievance-resolution", "assign", id=item, employee=str(world.mgr.pk))
    command(world, client_for, world.mgr.user, "grievance-resolution", "resolve", id=item, note="Answered")
    command(world, client_for, world.emp.user, menu, "reopen", id=item, note="Question")
    assert command(world, client_for, world.emp.user, menu)["rows"][0]["status"] == "reopened"


def test_recurring_submission_and_verification(world, client_for):
    hr = world.hr.user
    day = str(today(world.company))
    ids = {}
    for key in ("category", "type", "frequency"):
        menu = "compliance-" + key + "-master"
        command(world, client_for, hr, menu, "create", code="monthly", title=key, effective=day)
        ids[key] = command(world, client_for, hr, menu)["rows"][0]["id"]
    command(
        world,
        client_for,
        hr,
        "compliance-register",
        "create",
        title="Filing",
        due=day,
        category=ids["category"],
        kind=ids["type"],
        frequency=ids["frequency"],
        employee=str(world.emp.pk),
    )
    menu = "compliance-submission"
    entry = command(world, client_for, world.emp.user, menu)["rows"][0]["id"]
    assert not command(world, client_for, world.emp2.user, menu)["rows"]
    for _ in range(2):
        command(world, client_for, hr, "compliance-calendar", "remind", id=entry)
    command(world, client_for, world.emp.user, menu, "submit", id=entry, receipt="receipt", pdf=PDF)
    command(world, client_for, hr, menu, "verify", id=entry)
    with tenant_context(world.tenant.pk):
        assert m.ComplianceReminder.objects.count() == 1
        assert m.ComplianceEntry.objects.get(previous_id=entry).due > today(world.company)


def test_statutory_revision_and_scope(world, client_for):
    hr = world.hr.user
    master = "statutory-form-master"
    command(world, client_for, hr, master, "create", code="F", title="Filing", effective=str(today(world.company)))
    form = command(world, client_for, hr, master)["rows"][0]["id"]
    menu = "statutory-forms"
    for number in (1, 2):
        command(
            world,
            client_for,
            world.emp.user,
            menu,
            "submit",
            form=form,
            reference="Ref",
            receipt="A",
            pdf=PDF,
        )
        row = command(world, client_for, hr, menu)["rows"][0]
        assert row["version"] == number
        command(world, client_for, hr, menu, "verify", id=row["id"])
    assert not command(world, client_for, world.emp2.user, menu)["rows"]


def test_notice_disclosure_and_reply(world, client_for, monkeypatch):
    monkeypatch.setattr("modules.hrms.services.disciplinary.render", lambda *args: b"%PDF-1.4\nnotice\n%%EOF")
    hr = world.hr.user
    day = str(today(world.company))
    category = "disciplinary-action-master"
    template = "notice-template-master"
    command(world, client_for, hr, category, "create", code="A", title="Action", effective=day)
    command(world, client_for, hr, template, "create", code="T", title="Letter", effective=day, template="Respond")
    menu = "disciplinary-action"
    command(
        world,
        client_for,
        hr,
        menu,
        "record",
        employee=str(world.emp.pk),
        incident=day,
        category=command(world, client_for, hr, category)["rows"][0]["id"],
        note="Review",
    )
    incident = command(world, client_for, hr, menu)["rows"][0]["id"]
    notice = "show-cause-notice"
    command(
        world,
        client_for,
        hr,
        notice,
        "draft",
        incident_id=incident,
        due=day,
        template_id=command(world, client_for, hr, template)["rows"][0]["id"],
        note="Request",
    )
    assert not command(world, client_for, world.emp.user, notice)["rows"]
    key = command(world, client_for, hr, notice)["rows"][0]["id"]
    command(world, client_for, hr, notice, "issue", id=key, expected=403)
    command(world, client_for, world.admin, notice, "issue", id=key)
    assert not command(world, client_for, world.emp2.user, notice)["rows"]
    command(world, client_for, world.emp.user, notice, "reply", id=key, note="Response")
    command(world, client_for, world.admin, menu, "decide", id=incident, note="Reviewed")
    command(world, client_for, world.admin, menu, "close", id=incident, note="No further action")
    assert command(world, client_for, hr, menu)["rows"][0]["status"] == "closed"


def test_report_catalogue(world, client_for):
    menu = "compliance-reports"
    rows = command(world, client_for, world.hr.user, menu)["rows"]
    assert len(rows) == 13
    assert all("case" not in row["title"].lower() for row in rows)
    result = command(world, client_for, world.hr.user, menu, "export", report="Register", format="Excel")
    assert result["filename"] == "report.xlsx"
