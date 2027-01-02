from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Attendance, Holiday, LeaveBalance, LeaveType

from .conftest import next_weekday

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"


def future_monday():
    return next_weekday(timezone.localdate() + timedelta(days=10), lambda d: d.weekday() == 0)


def cl(world):
    with tenant_context(world.tenant.id):
        return LeaveType.objects.get(code="CL")


def apply(client, world, start, end=None, **extra):
    return client.post(
        f"{B}/leave-requests/",
        {
            "leave_type": str(cl(world).id),
            "start_date": str(start),
            "end_date": str(end or start),
            **extra,
        },
        format="json",
    )


def balance(world, emp, start):
    with tenant_context(world.tenant.id):
        return LeaveBalance.objects.get(employee=emp, leave_type__code="CL", year=start.year)


def test_apply_reserves_balance_then_manager_approval_consumes_it(world, client_for):
    start = future_monday()
    res = apply(client_for(world.emp.user), world, start)
    assert res.status_code == 201 and res.json()["days"] == "1.0"
    assert (balance(world, world.emp, start).pending, balance(world, world.emp, start).used) == (
        Decimal("1"),
        Decimal("0"),
    )

    res = client_for(world.mgr.user).post(f"{B}/leave-requests/{res.json()['id']}/approve/", {"note": "ok"})
    assert res.status_code == 200 and res.json()["status"] == "approved"
    b = balance(world, world.emp, start)
    assert (b.pending, b.used, b.available) == (Decimal("0"), Decimal("1"), Decimal("1"))
    with tenant_context(world.tenant.id):
        assert Attendance.objects.filter(employee=world.emp, date=start, status="on_leave").exists()


def test_nobody_approves_own_leave_even_hr(world, client_for):
    res = apply(client_for(world.hr.user), world, future_monday())
    assert client_for(world.hr.user).post(f"{B}/leave-requests/{res.json()['id']}/approve/").status_code == 403


def test_only_the_teams_manager_or_hr_can_approve(world, client_for):
    rid = apply(client_for(world.emp.user), world, future_monday()).json()["id"]
    assert client_for(world.other_mgr.user).post(f"{B}/leave-requests/{rid}/approve/").status_code == 404  # not visible
    assert client_for(world.emp2.user).post(f"{B}/leave-requests/{rid}/approve/").status_code == 404
    assert client_for(world.hr.user).post(f"{B}/leave-requests/{rid}/approve/").status_code == 200


def test_reject_releases_balance(world, client_for):
    start = future_monday()
    rid = apply(client_for(world.emp.user), world, start).json()["id"]
    assert client_for(world.mgr.user).post(f"{B}/leave-requests/{rid}/reject/", {"note": "busy"}).status_code == 200
    assert balance(world, world.emp, start).available == Decimal("2")


def test_insufficient_balance_and_overlap(world, client_for):
    start = future_monday()
    emp = client_for(world.emp.user)
    assert apply(emp, world, start, start + timedelta(days=4)).status_code == 400  # 5 days > quota 2
    assert apply(emp, world, start).status_code == 201
    assert apply(emp, world, start).status_code == 400  # overlap


def test_weekends_and_holidays_do_not_count(world, client_for):
    mon = future_monday()
    if (mon + timedelta(days=6)).year != mon.year:
        mon += timedelta(days=7)
    with tenant_context(world.tenant.id):
        Holiday.objects.create(company=world.company, date=mon + timedelta(days=1), name="Local holiday")
    res = apply(client_for(world.emp.user), world, mon, mon + timedelta(days=6))  # Mon..Sun, Tue is holiday
    assert res.status_code == 400  # 4 working days > quota 2 (proves weekend+holiday excluded: not 7)
    assert "4.0 requested" in res.json()["detail"]


def test_half_day(world, client_for):
    res = apply(client_for(world.emp.user), world, future_monday(), is_half_day=True)
    assert res.json()["days"] == "0.5"


def test_cancel_approved_restores_balance_and_attendance(world, client_for):
    start = future_monday()
    rid = apply(client_for(world.emp.user), world, start).json()["id"]
    client_for(world.mgr.user).post(f"{B}/leave-requests/{rid}/approve/")
    assert client_for(world.emp.user).post(f"{B}/leave-requests/{rid}/cancel/").status_code == 200
    assert balance(world, world.emp, start).available == Decimal("2")
    with tenant_context(world.tenant.id):
        assert not Attendance.objects.filter(employee=world.emp, date=start).exists()


def test_cannot_decide_twice_and_cannot_cancel_others(world, client_for):
    rid = apply(client_for(world.emp.user), world, future_monday()).json()["id"]
    assert client_for(world.emp2.user).post(f"{B}/leave-requests/{rid}/cancel/").status_code == 404
    client_for(world.mgr.user).post(f"{B}/leave-requests/{rid}/approve/")
    assert client_for(world.mgr.user).post(f"{B}/leave-requests/{rid}/approve/").status_code == 400


def test_balances_visibility(world, client_for):
    year = timezone.localdate().year + 1
    assert client_for(world.emp.user).get(f"{B}/leave-balances/").json()["count"] == 1
    assert client_for(world.mgr.user).get(f"{B}/leave-balances/").json()["count"] == 3  # self + 2 reports
    assert client_for(world.emp.user).post(f"{B}/leave-balances/allocate/", {"year": year}).status_code == 403
    assert client_for(world.hr.user).post(f"{B}/leave-balances/allocate/", {"year": year}).json()["created"] == 6


def test_carry_forward(world, client_for):
    with tenant_context(world.tenant.id):
        lt = LeaveType.objects.get(code="CL")
        lt.carry_forward, lt.max_carry_forward = True, Decimal("1")
        lt.save()
    year = timezone.localdate().year
    res = client_for(world.hr.user).post(f"{B}/leave-balances/allocate/", {"year": year + 1})
    assert res.status_code == 200
    with tenant_context(world.tenant.id):
        nxt = LeaveBalance.objects.get(employee=world.emp, leave_type=lt, year=year + 1)
    assert nxt.carried_forward == Decimal("1")  # unused 2, capped at max_carry_forward 1
