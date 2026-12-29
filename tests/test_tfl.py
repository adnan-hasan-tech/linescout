from typing import NoReturn

import httpx2
import pytest
from pydantic import ValidationError

from app.config import get_settings
from app.tfl import TfLError, get_line_statuses

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def fake_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TFL_APP_KEY", "test-key")
    monkeypatch.setenv("DATABASE_URL", "test-url")
    get_settings.cache_clear()


async def test_get_line_statuses_returns_lines() -> None:
    # Stands in for TfL: MockTransport sends every request here instead of the network
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json=[
                {
                    "id": "victoria",
                    "name": "Victoria",
                    "modeName": "tube",
                    "lineStatuses": [
                        {
                            "statusSeverity": 10,
                            "statusSeverityDescription": "Good Service",
                        }
                    ],
                }
            ],
        )

    transport = httpx2.MockTransport(handler)

    async with httpx2.AsyncClient(transport=transport) as client:
        lines = await get_line_statuses(client)

    assert len(lines) == 1
    assert lines[0].name == "Victoria"
    assert lines[0].statuses[0].severity == 10


async def test_get_line_statuses_raises_on_error_status() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500)

    transport = httpx2.MockTransport(handler)

    async with httpx2.AsyncClient(transport=transport) as client:
        with pytest.raises(TfLError) as exc_info:
            await get_line_statuses(client)

    assert isinstance(exc_info.value.__cause__, httpx2.HTTPStatusError)


async def test_get_line_statuses_raises_on_timeout() -> None:
    def handler(request: httpx2.Request) -> NoReturn:
        raise httpx2.TimeoutException("timed out")

    transport = httpx2.MockTransport(handler)

    async with httpx2.AsyncClient(transport=transport) as client:
        with pytest.raises(TfLError) as exc_info:
            await get_line_statuses(client)

    assert isinstance(exc_info.value.__cause__, httpx2.TimeoutException)


async def test_get_line_statuses_raises_on_invalid_data() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200,
            json=[
                {
                    "id": "victoria",
                    "name": "Victoria",
                    "modeName": "tube",
                }
            ],
        )

    transport = httpx2.MockTransport(handler)

    async with httpx2.AsyncClient(transport=transport) as client:
        with pytest.raises(TfLError) as exc_info:
            await get_line_statuses(client)

    assert isinstance(exc_info.value.__cause__, ValidationError)


async def test_get_line_statuses_sends_key_in_header_not_url() -> None:
    sent_requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent_requests.append(request)

        return httpx2.Response(
            200,
            json=[],
        )

    transport = httpx2.MockTransport(handler)

    async with httpx2.AsyncClient(transport=transport) as client:
        await get_line_statuses(client)

    assert sent_requests[0].headers["app_key"] == "test-key"
    assert "test-key" not in str(sent_requests[0].url)
