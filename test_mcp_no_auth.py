import asyncio
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    async with httpx2.AsyncClient() as http_client:
        async with streamable_http_client(
            "http://127.0.0.1:8020/mcp/",
            http_client=http_client
        ) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "search_restaurants",
                    {"city": "Bengaluru"}
                )

                print("Invalid-token test result:")
                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

                print("Tool error:", result.is_error)

asyncio.run(main())
