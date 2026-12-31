import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.services import employee_code


@pytest.mark.django_db
def test_sequence_and_manual_claims(world):
    with tenant_context(world.tenant.pk):
        actor = world.admin
        employee_code.reserve(actor=actor, code="as2130")
        assert employee_code.preview() == "AS2131"
        assert employee_code.reserve(actor=actor, code=None).code == "AS2131"
        with pytest.raises(DomainError):
            employee_code.reserve(actor=actor, code="AS2130")
        with pytest.raises(DomainError):
            employee_code.reserve(actor=actor, code=world.emp.employee_code)
