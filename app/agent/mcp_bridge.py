
import os
import json
import httpx2

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "https://twiggy-genie-backend-6dbt.onrender.com/mcp/"
)

MCP_TIMEOUT = 30.0

ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "clear_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


def validate_token(token: str):
    if not token or not token.strip():
        raise ValueError("A valid user access token is required.")


def make_http_client(bearer_token: str):
    """HTTP client for MCP, allowing slow tools to finish."""

    return httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {bearer_token}"},
        timeout=MCP_TIMEOUT,
    )


async def get_mcp_tools(bearer_token: str):
    """Retrieve available MCP tools and their input schemas."""

    validate_token(bearer_token)

    async with make_http_client(bearer_token) as http_client:
        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                result = await session.list_tools()

                return [
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "input_schema": tool.input_schema,
                    }
                    for tool in result.tools
                    if tool.name in ALLOWED_TOOLS
                ]


async def call_mcp_tool(
    bearer_token: str,
    tool_name: str,
    arguments: dict,
):
    """Execute one approved MCP tool for the authenticated user."""

    validate_token(bearer_token)

    if tool_name not in ALLOWED_TOOLS:
        raise ValueError("This MCP tool is not allowed.")

    async with make_http_client(bearer_token) as http_client:
        async with streamable_http_client(
            MCP_SERVER_URL,
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                result = await session.call_tool(
                    tool_name,
                    arguments,
                )

                content = []

                # Read normal text content.
                for item in (result.content or []):
                    if hasattr(item, "text"):
                        content.append(item.text)

                # Read structured content if available.
                structured_content = getattr(
                    result,
                    "structuredContent",
                    None,
                )

                if structured_content is None:
                    structured_content = getattr(
                        result,
                        "structured_content",
                        None,
                    )

                if structured_content is not None:
                    content.append(
                        json.dumps(
                            structured_content,
                            ensure_ascii=False,
                            default=str,
                        )
                    )

                return {
                    "tool": tool_name,
                    "is_error": result.is_error,
                    "content": content,
                }
