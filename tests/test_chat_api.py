import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base
from app.models import User
from app.routers import chat
from app.security import create_access_token


@pytest.fixture
def api(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)

    with session() as db:
        db.add(User(id=1, email="a@b.test", password_hash="x", city="Bengaluru"))
        db.commit()

    calls = []

    async def fake_agent(user_message, bearer_token):
        calls.append(user_message)
        return {"reply": "ok", "tool_calls": [], "tool_results": []}

    monkeypatch.setattr(chat, "SessionLocal", session)
    monkeypatch.setattr(chat, "chat_with_tools", fake_agent)

    app = FastAPI()
    app.include_router(chat.router)
    return TestClient(app), calls


def post(client, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return client.post("/api/chat", json={"message": "hi"}, headers=headers)


def expired_token():
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    return jwt.encode(
        {"sub": "1", "exp": past},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


@pytest.mark.parametrize(
    "make_token",
    [
        lambda: None,
        lambda: "garbage",
        expired_token,
        lambda: create_access_token(999),
    ],
    ids=["missing", "garbage", "expired", "unknown-user"],
)
def test_bad_token_is_rejected_before_the_agent_runs(api, make_token):
    client, calls = api
    assert post(client, make_token()).status_code == 401
    assert calls == []


def test_valid_token_keeps_response_shape(api):
    client, _ = api
    response = post(client, create_access_token(1))
    assert response.status_code == 200
    assert response.json() == {"reply": "ok", "tool_calls": [], "tool_results": []}


def upstream_error(status_code):
    error = RuntimeError("upstream")
    error.status_code = status_code
    return error


@pytest.mark.parametrize(
    "error, expected",
    [
        (asyncio.TimeoutError(), 504),
        (upstream_error(429), 429),
        (upstream_error(503), 503),
        (upstream_error(401), 500),
        (RuntimeError("secret detail"), 500),
    ],
)
def test_agent_failures_map_to_status_codes(api, monkeypatch, error, expected):
    client, _ = api

    async def failing_agent(**kwargs):
        raise error

    monkeypatch.setattr(chat, "chat_with_tools", failing_agent)
    response = post(client, create_access_token(1))

    assert response.status_code == expected
    assert "secret detail" not in response.text
