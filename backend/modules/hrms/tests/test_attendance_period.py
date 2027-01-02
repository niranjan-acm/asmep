from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import AttendancePunch
from modules.hrms.services.attendance_period import change_period
from modules.hrms.services.attendance_service import record_punches


@pytest.mark.django_db
def test_lock_and_reopen(world):
    with tenant_context(world.tenant.pk):
        params = dict(actor=world.hr.user, company=world.company, month=date(2025, 2, 1), reason="Month review")
        with pytest.raises(DomainError):
            change_period(**params, locked=True, reconciled=False)
        change_period(**params, locked=True, reconciled=True)
        entries = [(world.emp, datetime(2025, 2, 3, 9, tzinfo=ZoneInfo(world.company.timezone)))]
        with pytest.raises(DomainError):
            record_punches(entries=entries, source="web")
        assert not AttendancePunch.objects.exists()
        change_period(**params, locked=False, reconciled=False)
        assert record_punches(entries=entries, source="web")["created"] == 1
