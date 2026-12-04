from app.clients.django_client import DjangoClient
from app.tools import pmg_tools  # noqa: F401  (registers tools)
from app.tools.base import all_tools, call_tool


async def run(message: str, client: DjangoClient) -> dict:
    """Placeholder orchestrator. Replace the keyword routing with an LLM tool-calling loop:
    1) send message + tool schemas to the LLM, 2) execute requested tool via call_tool(),
    3) require confirmation for write tools, 4) return the final answer."""
    if "project" in message.lower():
        data = await call_tool("pmg_list_projects", client)
        return {"answer": f"You have {data.get('count', 0)} project(s).", "data": data}
    return {"answer": "I can help with projects for now.", "tools": list(all_tools())}
