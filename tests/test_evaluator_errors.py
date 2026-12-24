import httpx

from scripts.evaluate_agent import evaluate_one


def test_error_result_includes_server_message():
    def handler(request):
        if request.url.path == "/api/eval/token":
            return httpx.Response(200, json={"token": "t"})
        return httpx.Response(429, json={"detail": "rate limited"})

    client = httpx.Client(
        base_url="http://test", transport=httpx.MockTransport(handler)
    )
    intent = {"id": 1, "text": "hi", "profile": {"city": "Bengaluru", "diet": "veg"}}

    result = evaluate_one(client, intent, {})

    assert result["status"] == "ERROR"
    assert "rate limited" in " ".join(result["review_notes"])
