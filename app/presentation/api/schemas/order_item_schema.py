from typing import Annotated

from pydantic import Field

from app.domain.validation import MAX_QUANTITY
from app.presentation.api.schemas.common import (
    MoneyOutput,
    RequestModel,
    ResourceId,
    ResponseModel,
)

Quantity = Annotated[int, Field(ge=1, le=MAX_QUANTITY)]


class OrderItemCreateRequest(RequestModel):
    product_id: ResourceId
    quantity: Quantity


class OrderItemUpdateRequest(RequestModel):
    """Only the quantity can change. The product and the price are fixed."""

    quantity: Quantity


class OrderItemResponse(ResponseModel):
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: MoneyOutput
    subtotal: MoneyOutput
