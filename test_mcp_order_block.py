import asyncio
import httpx2
from app.agent.mcp_bridge import call_mcp_tool

async def main():
    async with httpx2.AsyncClient() as api:
        response = await api.post(
            "http://127.0.0.1:8020/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Bengaluru",
                "budget": 500,
            },
        )
        response.raise_for_status()
        token = response.json()["token"]

    result = await call_mcp_tool(
        token,
        "place_order",
        {
            "confirmation_id": "test-confirmation",
            "explicitly_confirmed": True,
        },
    )

    print("\nORDER SECURITY TEST")
    print(result)

asyncio.run(main())
