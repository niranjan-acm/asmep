from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from kernel.contracts.registry import Provider


@dataclass(frozen=True)
class Workforce:
    """Validate company, optional branch and optional manager IDs."""

    valid_project_links: Callable[[UUID, UUID | None, UUID | None], bool]


workforce = Provider(Workforce)
