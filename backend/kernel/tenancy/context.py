"""Request/task-scoped current tenant. Fail-closed: no tenant => TenantManager returns nothing."""

from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID

_current_tenant: ContextVar[UUID | None] = ContextVar("current_tenant", default=None)


def get_current_tenant_id() -> UUID | None:
    return _current_tenant.get()


def set_current_tenant(tenant_id: UUID | None):
    return _current_tenant.set(tenant_id)


def clear_current_tenant() -> None:
    _current_tenant.set(None)


@contextmanager
def tenant_context(tenant_id: UUID | None):
    token = _current_tenant.set(tenant_id)
    try:
        yield
    finally:
        _current_tenant.reset(token)
