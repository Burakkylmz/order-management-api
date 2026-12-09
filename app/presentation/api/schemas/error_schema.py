from typing import Any

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """One problem inside an error. Never contains the submitted value."""

    location: str
    message: str
    type: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail]


class ErrorResponse(BaseModel):
    error: ErrorBody


_DESCRIPTIONS = {
    404: "Resource not found",
    409: "Business rule or state conflict",
    422: "Request validation failure",
    500: "Unexpected server failure",
    503: "Temporary database availability failure",
}


def error_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI ``responses`` entries that describe the error contract."""
    return {
        status: {"model": ErrorResponse, "description": _DESCRIPTIONS[status]}
        for status in statuses
    }
