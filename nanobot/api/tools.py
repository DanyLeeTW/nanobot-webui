"""Tools API endpoint for frontend integration."""

from __future__ import annotations

from aiohttp import web


async def handle_tools(request: web.Request) -> web.Response:
    """GET /api/tools - Return list of available tools.

    Returns tool information for the frontend Tool Registry.
    """
    # Built-in tools available in nanobot
    tools = [
        {
            "name": "web_search",
            "icon": "🔍",
            "description": "Search the web with multi-engine routing",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "read_file",
            "icon": "📄",
            "description": "Read contents of a file",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "write_file",
            "icon": "✏️",
            "description": "Write content to a file",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "edit_file",
            "icon": "✂️",
            "description": "Edit a file with precise string replacement",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "exec",
            "icon": "⚡",
            "description": "Execute a shell command",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "search_memory",
            "icon": "🧠",
            "description": "Semantic search over vector memory",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "schedule",
            "icon": "📅",
            "description": "Create a scheduled task (cron or one-shot)",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "create_tool",
            "icon": "🔧",
            "description": "Create a new runtime Python tool",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "self_check",
            "icon": "🩺",
            "description": "Run system diagnostics and health check",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "send_message",
            "icon": "💬",
            "description": "Send a notification message",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "bash",
            "icon": "🖥️",
            "description": "Execute bash commands in workspace",
            "usageCount": 0,
            "status": "idle"
        },
        {
            "name": "python",
            "icon": "🐍",
            "description": "Execute Python code",
            "usageCount": 0,
            "status": "idle"
        },
    ]

    # Get agent_loop to check for MCP tools
    agent_loop = request.app.get("agent_loop")
    if agent_loop and hasattr(agent_loop, "_mcp_clients"):
        # Add MCP tools if available
        try:
            for server_name, client in agent_loop._mcp_clients.items():
                if hasattr(client, "tools"):
                    for tool_name, tool_info in client.tools.items():
                        tools.append({
                            "name": f"mcp_{server_name}_{tool_name}",
                            "icon": "🔌",
                            "description": tool_info.get("description", f"MCP tool from {server_name}"),
                            "usageCount": 0,
                            "status": "idle"
                        })
        except Exception:
            pass  # MCP tools are optional

    return web.json_response({"tools": tools})
