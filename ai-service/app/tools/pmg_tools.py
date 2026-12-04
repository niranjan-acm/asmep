from app.clients.django_client import DjangoClient
from app.tools.base import Tool, register


async def list_projects(client: DjangoClient, status: str | None = None) -> dict:
    params = {"status": status} if status else {}
    return await client.get("/api/v1/pmg/projects/", **params)


register(
    Tool(
        name="pmg_list_projects",
        description="List the user's projects, optionally filtered by status.",
        fn=list_projects,
    )
)
