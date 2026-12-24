import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import chat


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer garbage"}])
def test_bad_token_never_reaches_agent(monkeypatch, headers):
    calls = []

    async def fake_agent(**kwargs):
        calls.append(kwargs)
        return {}

    monkeypatch.setattr(chat, "chat_with_tools", fake_agent)
    app = FastAPI()
    app.include_router(chat.router)

    response = TestClient(app).post("/api/chat", json={"message": "hi"}, headers=headers)

    assert response.status_code == 401
    assert calls == []
