from datetime import datetime, timedelta
from datetime import timezone as dtz

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Attendance, AttendancePunch

from .conftest import next_weekday

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"
IST = dtz(timedelta(hours=5, minutes=30))


def yesterday_workday():
    return next_weekday(timezone.localdate() - timedelta(days=1), lambda d: d.weekday() < 5, step=-1)


def at(day, h, m):
    return datetime(day.year, day.month, day.day, h, m, tzinfo=IST).isoformat()


@pytest.fixture
def device(world, client_for):
    res = client_for(world.hr.user).post(f"{B}/biometric-devices/", {"name": "Gate"}, format="json")
    assert res.status_code == 201
    assert "api_key" in res.json()
    from rest_framework.test import APIClient

    c = APIClient()
    c.credentials(HTTP_X_DEVICE_KEY=res.json()["api_key"])
    return c


def attendance_of(world, emp, day):
    with tenant_context(world.tenant.id):
        return Attendance.objects.get(employee=emp, date=day)


def test_biometric_punches_build_attendance(world, device):
    day = yesterday_workday()
    res = device.post(
        f"{B}/biometric/punches/",
        {
            "punches": [
                {
                    "employee_code": "E1",
                    "timestamp": at(day, 9, 25),
                },  # late (shift 09:00 + 10 min grace)
                {"employee_code": "E1", "timestamp": at(day, 18, 5)},
                {"employee_code": "E2", "timestamp": at(day, 9, 0)},  # only one punch
                {"employee_code": "E2", "timestamp": at(day, 13, 30)},  # 4.5h -> half day
                {"employee_code": "NOPE", "timestamp": at(day, 9, 0)},
            ]
        },
        format="json",
    )
    assert res.status_code == 200 and res.json()["created"] == 4 and res.json()["rejected_codes"] == ["NOPE"]
    a1, a2 = attendance_of(world, world.emp, day), attendance_of(world, world.emp2, day)
    assert (a1.status, a1.is_late, a1.work_minutes) == ("present", True, 520)
    assert a2.status == "half_day"


def test_duplicate_punches_are_idempotent(world, device):
    day = yesterday_workday()
    body = {"punches": [{"employee_code": "E1", "timestamp": at(day, 9, 0)}]}
    assert device.post(f"{B}/biometric/punches/", body, format="json").json()["created"] == 1
    assert device.post(f"{B}/biometric/punches/", body, format="json").json() == {
        "created": 0,
        "duplicates": 1,
        "rejected_codes": [],
    }


def test_device_auth(world, client_for):
    from rest_framework.test import APIClient

    bad = APIClient()
    bad.credentials(HTTP_X_DEVICE_KEY="wrong")
    assert bad.post(f"{B}/biometric/punches/", {"punches": []}, format="json").status_code == 401
    assert APIClient().post(f"{B}/biometric/punches/", {"punches": []}, format="json").status_code in (401, 403)
    # a normal user JWT/session cannot use the device endpoint, and non-HR cannot register devices
    assert client_for(world.emp.user).post(f"{B}/biometric/punches/", {"punches": []}, format="json").status_code in (
        401,
        403,
    )
    assert client_for(world.emp.user).post(f"{B}/biometric-devices/", {"name": "x"}, format="json").status_code == 403


def test_deactivated_device_is_rejected(world, device, client_for):
    dev_id = client_for(world.hr.user).get(f"{B}/biometric-devices/").json()["results"][0]["id"]
    client_for(world.hr.user).patch(f"{B}/biometric-devices/{dev_id}/", {"is_active": False}, format="json")
    assert (
        device.post(
            f"{B}/biometric/punches/",
            {"punches": [{"employee_code": "E1", "timestamp": at(yesterday_workday(), 9, 0)}]},
            format="json",
        ).status_code
        == 401
    )


def test_web_punch_toggles_in_out(world, client_for):
    c = client_for(world.emp.user)
    assert c.post(f"{B}/attendance/punch/").json()["status"] == "incomplete"
    with tenant_context(world.tenant.id):
        assert AttendancePunch.objects.filter(employee=world.emp).count() == 1


def test_attendance_scope(world, device, client_for):
    day = yesterday_workday()
    device.post(
        f"{B}/biometric/punches/",
        {"punches": [{"employee_code": c, "timestamp": at(day, 9, 0)} for c in ("E1", "E2", "E3", "M1")]},
        format="json",
    )

    def seen(user):
        return sorted(r["employee_code"] for r in client_for(user).get(f"{B}/attendance/").json()["results"])

    assert seen(world.emp.user) == ["E1"]
    assert seen(world.mgr.user) == ["E1", "E2", "M1"]
    assert seen(world.hr.user) == ["E1", "E2", "E3", "M1"]


def test_regularization_flow_and_protection_from_later_punches(world, device, client_for):
    day = yesterday_workday()
    device.post(
        f"{B}/biometric/punches/",
        {"punches": [{"employee_code": "E1", "timestamp": at(day, 9, 0)}]},
        format="json",
    )
    emp = client_for(world.emp.user)
    res = emp.post(
        f"{B}/attendance-regularizations/",
        {
            "date": str(day),
            "requested_check_in": at(day, 9, 0),
            "requested_check_out": at(day, 18, 0),
            "reason": "forgot to punch out",
        },
        format="json",
    )
    assert res.status_code == 201
    rid = res.json()["id"]
    assert (
        emp.post(f"{B}/attendance-regularizations/{rid}/approve/").status_code == 403
    )  # visible to owner, but cannot self-approve
    assert client_for(world.other_mgr.user).post(f"{B}/attendance-regularizations/{rid}/approve/").status_code == 404
    assert client_for(world.mgr.user).post(f"{B}/attendance-regularizations/{rid}/approve/").status_code == 200
    a = attendance_of(world, world.emp, day)
    assert (a.status, a.is_regularized, a.work_minutes) == ("present", True, 540)
    # a late punch from the device must not overwrite the approved record
    device.post(
        f"{B}/biometric/punches/",
        {"punches": [{"employee_code": "E1", "timestamp": at(day, 10, 0)}]},
        format="json",
    )
    assert attendance_of(world, world.emp, day).work_minutes == 540


def test_regularization_validation(world, client_for):
    emp = client_for(world.emp.user)
    day = yesterday_workday()
    bad = emp.post(
        f"{B}/attendance-regularizations/",
        {
            "date": str(day),
            "requested_check_in": at(day, 18, 0),
            "requested_check_out": at(day, 9, 0),
            "reason": "x",
        },
        format="json",
    )
    assert bad.status_code == 400
    future = timezone.localdate() + timedelta(days=3)
    assert (
        emp.post(
            f"{B}/attendance-regularizations/",
            {
                "date": str(future),
                "requested_check_in": at(future, 9, 0),
                "requested_check_out": at(future, 18, 0),
                "reason": "x",
            },
            format="json",
        ).status_code
        == 400
    )
