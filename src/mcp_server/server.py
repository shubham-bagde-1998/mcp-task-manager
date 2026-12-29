from datetime import date
from typing import Literal
from uuid import uuid4

from fastmcp import FastMCP

from mcp_server.database import (
    delete_task_in_db,
    get_all_tasks,
    init_db,
    save_tasks,
    update_task_in_db,
    update_task_status_in_db,
)

mcp = FastMCP("MCP SERVER ACL")

Priority = Literal["low", "medium", "high"]


def check_date(value: str | None) -> None:
    """Allow an empty value or a YYYY-MM-DD date."""
    if value:
        date.fromisoformat(value)


@mcp.tool(name="create_task", description="Create a new task. due_date is YYYY-MM-DD, tags are comma separated")
def create_task(
    title: str,
    priority: Priority = "medium",
    description: str = "",
    due_date: str = "",
    tags: str = "",
) -> dict:
    check_date(due_date)
    task = {
        "task_id": str(uuid4()),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "todo",
        "due_date": due_date,
        "tags": tags,
    }
    save_tasks(task)
    return task


@mcp.tool(name="list_task", description="List all tasks in the database")
def list_task() -> list[dict]:
    return get_all_tasks()


@mcp.tool(name="update_task_status", description="Update a task status by its ID")
def update_task_status(
    task_id: str,
    status: Literal["todo", "in progress", "done"],
) -> dict:
    return update_task_status_in_db(task_id, status)


@mcp.tool(name="edit_task", description="Edit a task. Send only the fields to change")
def edit_task(
    task_id: str,
    title: str | None = None,
    priority: Priority | None = None,
    description: str | None = None,
    due_date: str | None = None,
    tags: str | None = None,
) -> dict:
    check_date(due_date)
    return update_task_in_db(
        task_id,
        {
            "title": title,
            "priority": priority,
            "description": description,
            "due_date": due_date,
            "tags": tags,
        },
    )


@mcp.tool(name="delete_task", description="Permanently delete a task by its ID")
def delete_task(task_id: str) -> dict:
    return delete_task_in_db(task_id)


if __name__ == "__main__":
    init_db()
    mcp.run(transport="http", port=8000)