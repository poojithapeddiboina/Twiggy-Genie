from app.agent import agent


def test_gemini_client_does_not_retry(monkeypatch):
    monkeypatch.setattr(agent.settings, "gemini_api_key", "test-key")

    client = agent.create_gemini_client()

    assert client._api_client._http_options.retry_options.attempts == 1
