import pytest

from .test_leave import cl, future_monday


@pytest.mark.django_db
def test_preview_no_reservation(world, client_for):
    client = client_for(world.emp.user)
    url = "/api/v1/hrms/leave-management/"
    day = future_monday()
    response = client.post(
        url,
        {
            "op": "preview",
            "payload": {"leave_type": str(cl(world).pk), "start_date": str(day), "end_date": str(day), "part": "pm"},
        },
        format="json",
    )
    assert response.status_code == 200
    assert float(response.json()["days"]) == 0.5
    result = client.get(url, {"year": day.year})
    assert result.status_code == 200
    assert not result.json()["requests"]


@pytest.mark.django_db
@pytest.mark.parametrize("scoped", [False, True], ids=["company", "employment"])
def test_period_policy_monthly_replay(world, client_for, scoped):
    from datetime import date

    from kernel.tenancy.context import tenant_context
    from modules.hrms.models import LeaveType
    from modules.hrms.services.attendance_policy import today

    api = client_for(world.hr.user)
    day = today(world.company)
    with tenant_context(world.tenant.pk):
        kind = LeaveType.objects.create(code="AC", name="Accrued")

    def command(op, **values):
        payload = {"company": str(world.company.pk), **values}
        response = api.post("/api/v1/hrms/leave-management/", {"op": op, "payload": payload}, format="json")
        assert response.status_code == 200, response.data
        return response.json()

    command("period", start=str(date(day.year, 1, 1)), end=str(date(day.year, 12, 31)))
    scope = {}
    if scoped:
        assert world.emp.employment_type
        scope["employment"] = world.emp.employment_type
    command(
        "policy",
        leave_type=str(kind.pk),
        name="Monthly",
        effective=str(day),
        frequency="monthly",
        quota=12,
        minimum=1,
        maximum=12,
        stages=["manager", "hr"],
        confirmed=True,
        **scope,
    )
    fields = {"employee": str(world.emp.pk), "leave_type": str(kind.pk), "day": str(day)}
    assert command("allocate", **fields)["processed"] == 1
    assert command("allocate", **fields)["processed"] == 0
