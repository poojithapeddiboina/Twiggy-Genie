from app.agent.mcp_bridge import make_http_client


def test_mcp_client_has_long_timeout_and_auth_header():
    client = make_http_client("abc")

    assert client.timeout.read == 30.0
    assert client.headers["Authorization"] == "Bearer abc"
