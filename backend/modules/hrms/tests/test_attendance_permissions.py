from datetime import date

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import AttendancePeriod


@pytest.mark.django_db
def test_register_scope(world, other_tenant, client_for):
    url = "/api/v1/hrms/attendance-management/"
    params = {"company": str(world.company.pk), "month": "2025-02-01"}
    for actor in (world.emp.user, world.mgr.user):
        client = client_for(actor)
        assert client.get(url, params).status_code == 403
        assert client.post(url, {**params, "op": "period"}, format="json").status_code == 403
    with tenant_context(world.tenant.pk):
        AttendancePeriod.objects.create(company=world.company, month=date(2025, 2, 1), locked=True, reason="Test")
    with tenant_context(other_tenant.pk):
        assert not AttendancePeriod.objects.filter(company=world.company).exists()
