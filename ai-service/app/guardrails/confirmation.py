from app.tools.base import Tool


def requires_confirmation(tool: Tool) -> bool:
    """Any tool that writes data must be confirmed by the user before it runs."""
    return tool.writes_data
