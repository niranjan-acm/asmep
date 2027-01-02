from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import AttendancePolicy
from modules.hrms.services.attendance_calculation import calculate


@pytest.mark.django_db
def test_policy_without_shift(world):
    with tenant_context(world.tenant.pk):
        emp = world.emp
        emp.shift = None
        day = date(2025, 1, 2)
        AttendancePolicy.objects.create(
            company=world.company,
            effective=day,
            start=time(9),
            end=time(18),
            full=480,
            half=240,
            grace=15,
            window=7,
        )

        def stamp(h, m=0):
            return datetime.combine(day, time(h, m), ZoneInfo(world.company.timezone))

        stamps = [stamp(9, 15), stamp(13), stamp(14), stamp(18, 15)]
        row = calculate(emp, day, stamps)
        assert (row["work_minutes"], row["break_minutes"], row["status"]) == (480, 60, "present")
        assert not row["is_late"]
        assert calculate(emp, day, stamps[:3])["status"] == "incomplete"
        assert calculate(emp, day, [stamp(9, 16), stamp(13, 16)])["is_late"]
        assert calculate(emp, day, [stamp(9), stamp(13)])["status"] == "half_day"
        assert calculate(emp, day, [stamp(9), stamp(12, 59)])["status"] == "absent"
