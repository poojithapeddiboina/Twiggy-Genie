import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    url = "http://127.0.0.1:8020/mcp/"

    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()

            print("\nMCP CONNECTION SUCCESSFUL!")
            print("\nRegistered tools:")
            for tool in result.tools:
                print("-", tool.name)

            print("\nTotal tools:", len(result.tools))

asyncio.run(main())
