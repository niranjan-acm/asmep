from datetime import date
from decimal import Decimal

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeaveType
from modules.hrms.services.leave_calculation import calculate


@pytest.mark.django_db
def test_cross_year_preview(world):
    with tenant_context(world.tenant.pk):
        result = calculate(
            actor=world.emp.user,
            employee=world.emp,
            leave_type=LeaveType.objects.get(code="CL"),
            start_date=date(2025, 12, 31),
            end_date=date(2026, 1, 1),
        )
        assert result["days"] == Decimal("2")
        assert len(result["groups"]) == 2
