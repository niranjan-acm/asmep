import pytest

from kernel.common.exceptions import PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.compliance_register import execute

pytestmark = pytest.mark.django_db


def test_other_tenant(world, other_tenant):
    with tenant_context(world.tenant.pk):
        execute(
            actor=world.hr.user,
            resource="compliance-masters",
            menu="policy-type-master",
            op="create",
            company=world.company.pk,
            payload={"code": "A", "title": "Policy", "effective": str(today(world.company))},
        )
        assert m.ComplianceMaster.objects.count() == 1
    with tenant_context(other_tenant.pk):
        assert not m.ComplianceMaster.objects.exists()
        with pytest.raises(PermissionDeniedError):
            execute(actor=world.hr.user, resource="compliance-masters", menu="policy-type-master", op="read")


@pytest.mark.parametrize(
    ("resource", "menu", "op"),
    [
        ("company-policies", "company-policies", "read"),
        ("my-policies", "policy-versions", "read"),
        ("confidential-cases", "confidential-posh-workflow", "approve"),
        ("statutory-forms", "statutory-forms", "verify"),
        ("compliance-reports", "compliance-reports", "export"),
        ("employee-notices", "warning-letters", "issue"),
    ],
)
def test_no_implicit_grants(world, resource, menu, op):
    with tenant_context(world.tenant.pk), pytest.raises(PermissionDeniedError):
        execute(actor=world.emp.user, resource=resource, menu=menu, op=op, company=world.company.pk)
