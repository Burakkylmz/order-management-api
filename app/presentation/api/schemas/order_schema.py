from datetime import datetime

from app.domain.enums import OrderStatus
from app.presentation.api.schemas.common import (
    MoneyOutput,
    RequestModel,
    ResourceId,
    ResponseModel,
)
from app.presentation.api.schemas.order_item_schema import OrderItemResponse


class OrderCreateRequest(RequestModel):
    customer_id: ResourceId


class OrderUpdateRequest(RequestModel):
    customer_id: ResourceId


class OrderSummaryResponse(ResponseModel):
    """An order without its items. Used by the order collection."""

    id: int
    customer_id: int
    status: OrderStatus
    total_amount: MoneyOutput
    created_at: datetime
    updated_at: datetime


class OrderDetailResponse(OrderSummaryResponse):
    """An order with its items. Used by single-order and confirmation responses."""

    items: list[OrderItemResponse]
