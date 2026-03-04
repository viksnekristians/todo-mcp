#!/usr/bin/env python3
import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_mcp():
    server_params = StdioServerParameters(
        command="python",
        args=["/home/kristiansv/www/todo_mcp/server.py"]
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # List available tools
            tools = await session.list_tools()
            print("Available tools:", [t.name for t in tools])

            # Add a test task
            result = await session.call_tool(
                "add_task",
                {"title": "Test task from MCP", "description": "Testing MCP connection"}
            )
            print("Added task:", result)

            # List tasks
            result = await session.call_tool("list_tasks", {})
            print("Current tasks:", result)

if __name__ == "__main__":
    asyncio.run(test_mcp())