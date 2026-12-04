class DomainError(Exception):
    """Business-rule violation. API layer maps this to HTTP 400."""


class TenantNotSetError(RuntimeError):
    """Tenant context missing when creating tenant-owned data."""


class PermissionDeniedError(Exception):
    """Actor is not allowed to do this. API layer maps this to HTTP 403."""
