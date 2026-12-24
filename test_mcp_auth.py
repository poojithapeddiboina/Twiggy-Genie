import asyncio
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    # Generate a fresh evaluation token
    async with httpx2.AsyncClient() as api:
        response = await api.post(
            "http://127.0.0.1:8020/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 300
            }
        )
        response.raise_for_status()
        token = response.json()["token"]

    print("Evaluation token generated successfully!")

    # Connect to MCP using the token
    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {token}"}
    ) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8020/mcp/",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                result = await session.call_tool(
                    "search_restaurants",
                    {"city": "Bengaluru", "open_only": True}
                )

                print("\nAuthenticated MCP tool call completed!")
                print("\nRestaurant search result:")

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

                print("\nTool returned error:", result.is_error)

asyncio.run(main())
