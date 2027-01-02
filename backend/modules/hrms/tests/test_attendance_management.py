from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Attendance, AttendancePunch
from modules.hrms.services.attendance_calculation import manual
from modules.hrms.services.attendance_service import record_punches


@pytest.mark.django_db
def test_manual_preserves_log(world):
    with tenant_context(world.tenant.pk):
        day = date(2025, 2, 3)
        start = datetime(2025, 2, 3, 9, tzinfo=ZoneInfo(world.company.timezone))
        manual(
            actor=world.hr.user,
            employee=world.emp,
            day=day,
            start=start,
            end=start.replace(hour=17),
            reason="Approved site visit",
            mode="OD",
        )
        record_punches(entries=[(world.emp, start)], source="web")
        assert AttendancePunch.objects.filter(employee=world.emp).count() == 1
        assert Attendance.objects.get(employee=world.emp, date=day).work_minutes == 480
