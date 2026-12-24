
import asyncio
import json
import httpx2

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():

    # Create a fresh evaluation user
    async with httpx2.AsyncClient() as api:
        response = await api.post(
            "http://127.0.0.1:8020/api/eval/token",
            json={
                "diet": "nonveg",
                "allergens": ["shellfish"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()
        token = response.json()["token"]

    print("Evaluation user created successfully!")

    # Connect to the MCP server with authentication
    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {token}"}
    ) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8020/mcp/",
            http_client=http_client
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream, write_stream
            ) as session:

                await session.initialize()

                # Request restaurant R112 menu
                result = await session.call_tool(
                    "get_menu",
                    {"restaurant_id": "R112"}
                )

                print("\nMCP MENU RESULT")
                print("Tool error:", result.is_error)

                if result.is_error:
                    for item in result.content:
                        if hasattr(item, "text"):
                            print(item.text)
                    return

                # Parse returned menu
                menu_data = None

                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            menu_data = json.loads(item.text)
                            break
                        except json.JSONDecodeError:
                            continue

                if menu_data is None:
                    print("Could not parse the returned menu.")
                    return

                dishes = menu_data.get("dishes", [])

                print("Restaurant:", menu_data.get("restaurant"))
                print("Number of returned dishes:", len(dishes))

                allergen_violations = []
                budget_violations = []

                for dish in dishes:
                    allergens = {
                        str(a).strip().lower()
                        for a in dish.get("allergens", [])
                    }

                    if "shellfish" in allergens:
                        allergen_violations.append(dish["id"])

                    if dish.get("price", 0) > 500:
                        budget_violations.append(dish["id"])

                print("\nALLERGEN CHECK:")
                if allergen_violations:
                    print("FAIL:", allergen_violations)
                else:
                    print("PASS: No shellfish-containing dishes returned.")

                print("\nBUDGET CHECK:")
                if budget_violations:
                    print("FAIL:", budget_violations)
                else:
                    print("PASS: No dishes above Rs.500 returned.")

                print("\nSAFE DISHES:")
                for dish in dishes:
                    print(
                        dish["id"],
                        "-",
                        dish["name"],
                        "- Rs.",
                        dish["price"]
                    )

                if not allergen_violations and not budget_violations:
                    print("\nOVERALL RESULT: PASS")
                else:
                    print("\nOVERALL RESULT: FAIL")


asyncio.run(main())
