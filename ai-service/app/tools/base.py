from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.clients.django_client import DjangoClient


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    fn: Callable[..., Awaitable[dict]]
    writes_data: bool = False  # write tools REQUIRE explicit user confirmation


Registry = dict[str, Tool]
_registry: Registry = {}


def register(tool: Tool) -> Tool:
    _registry[tool.name] = tool
    return tool


def all_tools() -> Registry:
    return dict(_registry)


async def call_tool(name: str, client: DjangoClient, **kwargs) -> dict:
    return await _registry[name].fn(client, **kwargs)
