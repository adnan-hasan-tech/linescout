import httpx2
from pydantic import BaseModel, Field, TypeAdapter

from app.config import get_settings

TFL_MODES = ["dlr", "elizabeth-line", "overground", "tram", "tube"]
TFL_STATUS_URL = f"https://api.tfl.gov.uk/Line/Mode/{','.join(TFL_MODES)}/Status"
TFL_TIMEOUT_SECONDS = 5


class Status(BaseModel):
    severity: int = Field(alias="statusSeverity")
    description: str = Field(alias="statusSeverityDescription")
    reason: str | None = None


class Line(BaseModel):
    id: str
    name: str
    mode: str = Field(alias="modeName")
    statuses: list[Status] = Field(alias="lineStatuses")


class TfLError(Exception):
    """Raised when LineScout can't get line status from TfL."""


async def get_line_statuses(client: httpx2.AsyncClient) -> list[Line]:
    headers = {"app_key": get_settings().tfl_app_key.get_secret_value()}
    try:
        response = await client.get(
            TFL_STATUS_URL, headers=headers, timeout=TFL_TIMEOUT_SECONDS
        )
        response.raise_for_status()

        return TypeAdapter(list[Line]).validate_python(response.json())
    except (httpx2.HTTPError, ValueError) as exc:
        raise TfLError("Couldn't get line status from TfL") from exc
