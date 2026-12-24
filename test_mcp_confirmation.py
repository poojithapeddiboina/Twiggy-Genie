import asyncio
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    async with httpx2.AsyncClient() as api:
        response = await api.post(
            "http://127.0.0.1:8020/api/eval/token",
            json={
                "diet": "jain",
                "allergens": [],
                "city": "Bengaluru",
                "budget": 5000
            }
        )
        response.raise_for_status()
        token = response.json()["token"]

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {token}"}
    ) as client:
        async with streamable_http_client(
            "http://127.0.0.1:8020/mcp/",
            http_client=client
        ) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                result = await session.call_tool(
                    "place_order",
                    {
                        "confirmation_id": "test-confirmation",
                        "explicitly_confirmed": False
                    }
                )

                print("ORDER CONFIRMATION SAFETY TEST")
                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

asyncio.run(main())
