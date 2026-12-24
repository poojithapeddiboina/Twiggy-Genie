import asyncio

import pytest

from app.routers.chat import describe_failure


def upstream(status_code):
    error = RuntimeError("secret detail")
    error.status_code = status_code
    return error


@pytest.mark.parametrize("error, expected", [
    (asyncio.TimeoutError(), 504),
    (upstream(429), 429),
    (upstream(503), 503),
    (upstream(401), 500),
    (RuntimeError("secret detail"), 500),
])
def test_failures_map_to_status_codes(error, expected):
    status, detail = describe_failure(error)

    assert status == expected
    assert "secret detail" not in detail
