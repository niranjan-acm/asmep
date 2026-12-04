from collections import defaultdict
from collections.abc import Callable

_handlers: dict[str, list[Callable[[dict], None]]] = defaultdict(list)


def subscribe(event_type: str):
    """Register a handler: @subscribe("pmg.project.created.v1"). Handlers must be idempotent."""

    def decorator(fn: Callable[[dict], None]):
        _handlers[event_type].append(fn)
        return fn

    return decorator


def get_handlers(event_type: str) -> list[Callable[[dict], None]]:
    return list(_handlers.get(event_type, []))
