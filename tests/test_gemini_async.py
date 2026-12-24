import asyncio
import types

import pytest

from app.agent import tool_agent


def fake_client(delay):
    async def create(**kwargs):
        await asyncio.sleep(delay)
        return types.SimpleNamespace(steps=[], output_text="ok", id="x")

    interactions = types.SimpleNamespace(create=create)
    return types.SimpleNamespace(aio=types.SimpleNamespace(interactions=interactions))


def setup(monkeypatch, delay):
    async def no_tools(token):
        return []

    monkeypatch.setattr(tool_agent, "create_gemini_client", lambda: fake_client(delay))
    monkeypatch.setattr(tool_agent, "build_gemini_tools", no_tools)


def test_parallel_chats_do_not_block_each_other(monkeypatch):
    setup(monkeypatch, 0.3)

    async def run():
        loop = asyncio.get_running_loop()
        start = loop.time()
        results = await asyncio.gather(
            *(tool_agent.chat_with_tools("hi", "token") for _ in range(3))
        )
        return results, loop.time() - start

    results, elapsed = asyncio.run(run())

    assert [r["reply"] for r in results] == ["ok"] * 3
    assert elapsed < 0.8


@pytest.mark.parametrize("limit", ["GEMINI_CALL_TIMEOUT", "CHAT_TIMEOUT"])
def test_slow_gemini_call_times_out(monkeypatch, limit):
    setup(monkeypatch, 5)
    monkeypatch.setattr(tool_agent, limit, 0.1)

    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(tool_agent.chat_with_tools("hi", "token"))
