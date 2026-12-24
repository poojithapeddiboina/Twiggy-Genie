import asyncio
import httpx2

from app.agent.mcp_bridge import get_mcp_tools, call_mcp_tool


async def main():
    async with httpx2.AsyncClient() as api:
        response = await api.post(
            "http://127.0.0.1:8020/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 300,
            },
        )
        response.raise_for_status()
        token = response.json()["token"]

    tools = await get_mcp_tools(token)

    print("\nMCP BRIDGE CONNECTED!")
    print("Available tools:", len(tools))

    for tool in tools:
        print("-", tool["name"])

    result = await call_mcp_tool(
        token,
        "search_restaurants",
        {"city": "Bengaluru", "open_only": True},
    )

    print("\nSEARCH TEST:")
    print(result)


asyncio.run(main())
