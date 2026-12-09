from datetime import datetime

from app.presentation.api.schemas.common import (
    MoneyInput,
    MoneyOutput,
    RequestModel,
    ResponseModel,
)


class ProductCreateRequest(RequestModel):
    name: str
    description: str | None = None
    price: MoneyInput
    is_active: bool = True


class ProductUpdateRequest(RequestModel):
    """PUT replaces every writable field.

    ``description`` may be null, but the key itself must be present.
    """

    name: str
    description: str | None
    price: MoneyInput
    is_active: bool


class ProductResponse(ResponseModel):
    id: int
    name: str
    description: str | None
    price: MoneyOutput
    is_active: bool
    created_at: datetime
    updated_at: datetime
