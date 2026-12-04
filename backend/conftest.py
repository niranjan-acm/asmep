import pytest

from kernel.accounts.models import User
from kernel.tenancy.context import clear_current_tenant
from kernel.tenancy.models import Tenant


@pytest.fixture(autouse=True)
def _reset_tenant_context():
    clear_current_tenant()
    yield
    clear_current_tenant()


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Acme Engineering", slug="acme")


@pytest.fixture
def other_tenant(db):
    return Tenant.objects.create(name="Other Co", slug="other")


@pytest.fixture
def user(tenant):
    return User.objects.create_user(username="alice", password="pw", tenant=tenant)
