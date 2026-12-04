"""Plugin registry: the shared discipline engine (drawings, revisions, RFIs, BOQ) stays generic;
each discipline contributes configuration only (checklists, templates, calculations)."""

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DisciplineConfig:
    key: str
    label: str
    review_checklist: list[str] = field(default_factory=list)
    calculations: dict[str, Callable] = field(default_factory=dict)


_registry: dict[str, DisciplineConfig] = {}


def register(config: DisciplineConfig) -> DisciplineConfig:
    _registry[config.key] = config
    return config


def all_disciplines() -> list[DisciplineConfig]:
    return list(_registry.values())


def get(key: str) -> DisciplineConfig:
    return _registry[key]
