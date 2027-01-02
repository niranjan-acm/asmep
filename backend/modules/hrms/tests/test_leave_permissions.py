import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeavePeriod, LeaveTransaction


@pytest.mark.django_db
def test_employee_scope(world, client_for, other_tenant):
    url = "/api/v1/hrms/leave-management/"
    client = client_for(world.emp.user)
    response = client.get(url, {"year": 2026})
    assert {p["id"] for p in response.json()["people"]} == {str(world.emp.pk)}
    denied = client.post(
        url,
        {"op": "period", "payload": {"company": str(world.company.pk), "start": "2027-01-01", "end": "2027-12-31"}},
        format="json",
    )
    assert denied.status_code == 403
    with tenant_context(other_tenant.pk):
        assert not LeavePeriod.objects.filter(company=world.company).exists()
        assert not LeaveTransaction.objects.filter(balance__employee=world.emp).exists()
