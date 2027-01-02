from typing import Generic, TypeVar

from django.core.exceptions import ImproperlyConfigured

T = TypeVar("T")


class Provider(Generic[T]):
    """Bind once during app startup. Never cache tenant data here."""

    def __init__(self, contract: type[T]) -> None:
        self.contract = contract
        self._provider: T | None = None

    def register(self, provider: T) -> None:
        if not isinstance(provider, self.contract):
            raise ImproperlyConfigured(f"Invalid provider for {self.contract.__name__}")
        if self._provider is not None and self._provider is not provider:
            raise ImproperlyConfigured(f"Duplicate provider for {self.contract.__name__}")
        self._provider = provider

    def get(self) -> T:
        if self._provider is None:
            raise ImproperlyConfigured(f"Missing provider for {self.contract.__name__}")
        return self._provider
