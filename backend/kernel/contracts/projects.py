from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from kernel.contracts.registry import Provider


@dataclass(frozen=True)
class Projects:
    """Validate project, company and branch IDs and return [id, label] option pairs."""

    project_matches: Callable[[UUID, UUID, UUID | None], bool]
    employee_project_options: Callable[[UUID, UUID | None], list[list[str]]]


projects = Provider(Projects)
