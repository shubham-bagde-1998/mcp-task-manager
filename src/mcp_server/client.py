import asyncio

from fastmcp import Client

SERVER_URL = "http://127.0.0.1:8000/mcp"


async def get_tool_from_server():
    async with Client(SERVER_URL) as client:
        tools = await client.list_tools()
        for tool in tools:
            print(tool.name, "-", tool.description)


async def update_task_status_from_mcp():
    async with Client(SERVER_URL) as client:
        result = await client.call_tool(
            "update_task_status",
            {
                "task_id": "d770812d-1626-4c56-beae-9b4f890e95cd",
                "status": "in progress",
            },
        )
        print(result.data)
        return result.data


async def list_tasks_using_mcp():
    async with Client(SERVER_URL) as client:
        result = await client.call_tool("list_task")
        print(result.data)
        return result.data


if __name__ == "__main__":
    asyncio.run(get_tool_from_server())
    asyncio.run(update_task_status_from_mcp())
    asyncio.run(list_tasks_using_mcp())