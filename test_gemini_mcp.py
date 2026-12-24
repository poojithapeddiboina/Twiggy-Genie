import asyncio
import httpx2

from app.agent.tool_agent import chat_with_tools


async def main():
    # Create one evaluation user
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

    print("\nEVALUATION USER CREATED!")

    # Step 1: Add Medu Vada
    add_result = await chat_with_tools(
        "Add one Medu Vada (dish ID D0007) to my cart.",
        token,
    )

    print("\n1. ADD TO CART")
    print(add_result["reply"])

    # Step 2: View cart using the same user
    cart_result = await chat_with_tools(
        "Show me my current cart.",
        token,
    )

    print("\n2. VIEW CART")
    print(cart_result["reply"])

    # Step 3: Preview order using the same user
    preview_result = await chat_with_tools(
        "Preview my current order. Do not place the order.",
        token,
    )

    print("\n3. ORDER PREVIEW")
    print(preview_result["reply"])

    print("\nPREVIEW TOOL CALLS:")
    for call in preview_result["tool_calls"]:
        print("-", call["name"], call["arguments"])

    print("\nPREVIEW TOOL RESULTS:")
    for item in preview_result["tool_results"]:
        print(item["name"], item["result"])


asyncio.run(main())
