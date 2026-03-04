#!/usr/bin/env python3
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

TASKS_FILE = "tasks.json"

class TodoServer:
    def __init__(self):
        self.tasks_file = TASKS_FILE
        self.ensure_tasks_file()

    def ensure_tasks_file(self):
        if not os.path.exists(self.tasks_file):
            with open(self.tasks_file, 'w') as f:
                json.dump([], f)

    def load_tasks(self) -> List[Dict[str, Any]]:
        with open(self.tasks_file, 'r') as f:
            return json.load(f)

    def save_tasks(self, tasks: List[Dict[str, Any]]):
        with open(self.tasks_file, 'w') as f:
            json.dump(tasks, f, indent=2)

    def add_task(self, title: str, description: str = "", priority: str = "medium") -> Dict[str, Any]:
        tasks = self.load_tasks()
        task = {
            "id": len(tasks) + 1,
            "title": title,
            "description": description,
            "priority": priority,
            "completed": False,
            "created_at": datetime.now().isoformat(),
            "completed_at": None
        }
        tasks.append(task)
        self.save_tasks(tasks)
        return task

    def list_tasks(self, filter_completed: Optional[bool] = None) -> List[Dict[str, Any]]:
        tasks = self.load_tasks()
        if filter_completed is not None:
            tasks = [t for t in tasks if t["completed"] == filter_completed]
        return tasks

    def complete_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        tasks = self.load_tasks()
        for task in tasks:
            if task["id"] == task_id:
                task["completed"] = True
                task["completed_at"] = datetime.now().isoformat()
                self.save_tasks(tasks)
                return task
        return None

    def uncomplete_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        tasks = self.load_tasks()
        for task in tasks:
            if task["id"] == task_id:
                task["completed"] = False
                task["completed_at"] = None
                self.save_tasks(tasks)
                return task
        return None

    def delete_task(self, task_id: int) -> bool:
        tasks = self.load_tasks()
        original_length = len(tasks)
        tasks = [t for t in tasks if t["id"] != task_id]
        if len(tasks) < original_length:
            self.save_tasks(tasks)
            return True
        return False

    def update_task(self, task_id: int, title: Optional[str] = None,
                   description: Optional[str] = None, priority: Optional[str] = None) -> Optional[Dict[str, Any]]:
        tasks = self.load_tasks()
        for task in tasks:
            if task["id"] == task_id:
                if title is not None:
                    task["title"] = title
                if description is not None:
                    task["description"] = description
                if priority is not None:
                    task["priority"] = priority
                self.save_tasks(tasks)
                return task
        return None

async def main():
    todo_server = TodoServer()
    server = Server("todo-assistant")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        return [
            types.Tool(
                name="add_task",
                description="Add a new task to the todo list",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Title of the task"
                        },
                        "description": {
                            "type": "string",
                            "description": "Detailed description of the task (optional)"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["low", "medium", "high"],
                            "description": "Priority level of the task (default: medium)"
                        }
                    },
                    "required": ["title"]
                }
            ),
            types.Tool(
                name="list_tasks",
                description="List all tasks or filter by completion status",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "filter": {
                            "type": "string",
                            "enum": ["all", "completed", "pending"],
                            "description": "Filter tasks by status (default: all)"
                        }
                    }
                }
            ),
            types.Tool(
                name="complete_task",
                description="Mark a task as completed",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "task_id": {
                            "type": "integer",
                            "description": "ID of the task to complete"
                        }
                    },
                    "required": ["task_id"]
                }
            ),
            types.Tool(
                name="uncomplete_task",
                description="Mark a completed task as pending",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "task_id": {
                            "type": "integer",
                            "description": "ID of the task to mark as pending"
                        }
                    },
                    "required": ["task_id"]
                }
            ),
            types.Tool(
                name="delete_task",
                description="Delete a task from the list",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "task_id": {
                            "type": "integer",
                            "description": "ID of the task to delete"
                        }
                    },
                    "required": ["task_id"]
                }
            ),
            types.Tool(
                name="update_task",
                description="Update an existing task",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "task_id": {
                            "type": "integer",
                            "description": "ID of the task to update"
                        },
                        "title": {
                            "type": "string",
                            "description": "New title for the task (optional)"
                        },
                        "description": {
                            "type": "string",
                            "description": "New description for the task (optional)"
                        },
                        "priority": {
                            "type": "string",
                            "enum": ["low", "medium", "high"],
                            "description": "New priority level (optional)"
                        }
                    },
                    "required": ["task_id"]
                }
            )
        ]

    @server.call_tool()
    async def handle_call_tool(
        name: str, arguments: dict | None
    ) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
        if name == "add_task":
            title = arguments.get("title")
            description = arguments.get("description", "")
            priority = arguments.get("priority", "medium")
            task = todo_server.add_task(title, description, priority)
            return [types.TextContent(
                type="text",
                text=f"Task added successfully: #{task['id']} - {task['title']}"
            )]

        elif name == "list_tasks":
            filter_type = arguments.get("filter", "all") if arguments else "all"
            filter_completed = None if filter_type == "all" else (filter_type == "completed")
            tasks = todo_server.list_tasks(filter_completed)

            if not tasks:
                return [types.TextContent(type="text", text="No tasks found.")]

            task_list = []
            for task in tasks:
                status = "✓" if task["completed"] else "○"
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(task["priority"], "")
                task_str = f"{status} #{task['id']} {priority_emoji} {task['title']}"
                if task["description"]:
                    task_str += f"\n  Description: {task['description']}"
                task_list.append(task_str)

            return [types.TextContent(
                type="text",
                text="\n".join(task_list)
            )]

        elif name == "complete_task":
            task_id = arguments.get("task_id")
            task = todo_server.complete_task(task_id)
            if task:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task['id']} marked as completed: {task['title']}"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task_id} not found"
                )]

        elif name == "uncomplete_task":
            task_id = arguments.get("task_id")
            task = todo_server.uncomplete_task(task_id)
            if task:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task['id']} marked as pending: {task['title']}"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task_id} not found"
                )]

        elif name == "delete_task":
            task_id = arguments.get("task_id")
            success = todo_server.delete_task(task_id)
            if success:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task_id} deleted successfully"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task_id} not found"
                )]

        elif name == "update_task":
            task_id = arguments.get("task_id")
            title = arguments.get("title")
            description = arguments.get("description")
            priority = arguments.get("priority")

            task = todo_server.update_task(task_id, title, description, priority)
            if task:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task['id']} updated successfully: {task['title']}"
                )]
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Task #{task_id} not found"
                )]

        else:
            return [types.TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]

    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="todo-assistant",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                )
            )
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())