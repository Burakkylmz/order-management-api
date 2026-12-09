"""Building blocks shared by the request and response schemas."""

from decimal import Decimal
from typing import Annotated

from fastapi import Path
from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# The largest value of SQLite's signed 64-bit INTEGER.
SQLITE_MAX_INTEGER = 2**63 - 1

# A positive identifier inside SQLite's integer range.
ResourceId = Annotated[int, Field(ge=1, le=SQLITE_MAX_INTEGER)]
ResourceIdPath = Annotated[int, Path(ge=1, le=SQLITE_MAX_INTEGER)]

# Monetary input is a plain decimal string such as "1250.99". Signs, exponents,
# separators and surrounding spaces are not accepted. The number of decimals and
# the allowed range are business rules and are checked by the domain.
MoneyInput = Annotated[
    str,
    Field(pattern=r"^[0-9]{1,20}(\.[0-9]{1,20})?$", examples=["1250.99"]),
]


def _format_money(amount: Decimal) -> str:
    return f"{amount:.2f}"


# Monetary output is always a string with exactly two decimals.
MoneyOutput = Annotated[
    Decimal, PlainSerializer(_format_money, return_type=str, when_used="always")
]


class RequestModel(BaseModel):
    """Strict request body: no type coercion and no unknown fields.

    System-controlled values such as ``id``, ``status`` or ``created_at`` are not
    declared on any request model, so sending them is rejected as an unknown field.
    """

    model_config = ConfigDict(extra="forbid", strict=True)


class ResponseModel(BaseModel):
    """Response built from an application DTO."""

    model_config = ConfigDict(from_attributes=True)
