import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    url = "http://127.0.0.1:8020/mcp/"

    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()

            for tool in result.tools:
                print("\n" + "=" * 60)
                print("TOOL:", tool.name)
                print("DESCRIPTION:", tool.description)
                print("INPUT SCHEMA:", tool.input_schema)

asyncio.run(main())
