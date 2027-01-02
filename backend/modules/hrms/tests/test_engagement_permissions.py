import pytest

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.engagement_master import CODES, MENUS
from modules.hrms.services.engagement_service import execute

pytestmark = pytest.mark.django_db


def invoke(world, actor, index, op="read", **payload):
    menu = CODES[index]
    return execute(actor=actor, resource=MENUS[menu][0], menu=menu, company=world.company.pk, op=op, payload=payload)


@pytest.mark.parametrize("index", [0, 1, 2, 3, 4, 6, 7, 8, 9, 17, 18, 26])
def test_employee_denied_management(world, index):
    with tenant_context(world.tenant.pk), pytest.raises(PermissionDeniedError):
        invoke(world, world.emp.user, index)


@pytest.mark.parametrize(
    ("index", "op"), [(10, "approve"), (19, "publish"), (23, "results"), (25, "approve"), (22, "approve")]
)
def test_employee_denied_decision(world, index, op):
    with tenant_context(world.tenant.pk), pytest.raises(PermissionDeniedError):
        invoke(world, world.emp.user, index, op)


def test_tenant_boundary(world, other_tenant):
    with tenant_context(world.tenant.pk):
        invoke(world, world.hr.user, 0, "create", code="A", title="Activities", effective=str(today(world.company)))
        assert m.EngagementCategory.objects.count() == 1
    with tenant_context(other_tenant.pk):
        assert not m.EngagementCategory.objects.exists()
        with pytest.raises(PermissionDeniedError):
            invoke(world, world.hr.user, 0)


def test_company_boundary(world):
    with tenant_context(world.tenant.pk):
        company = m.Company.objects.create(name="Elsewhere", timezone="Asia/Kolkata")
        with pytest.raises(DomainError):
            execute(actor=world.emp.user, menu="events", resource="engagement-events", op="read", company=company.pk)


def test_wrong_resource(world):
    with tenant_context(world.tenant.pk), pytest.raises(PermissionDeniedError):
        execute(
            actor=world.hr.user, menu="expenses", resource="engagement-dashboard", op="read", company=world.company.pk
        )
