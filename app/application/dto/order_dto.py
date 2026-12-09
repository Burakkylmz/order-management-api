from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.entities import Order, OrderItem
from app.domain.enums import OrderStatus


@dataclass(frozen=True)
class OrderItemDto:
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    @classmethod
    def from_entity(cls, item: OrderItem, order_id: int) -> OrderItemDto:
        if item.id is None:
            raise ValueError("Only a persisted order item can be converted to a DTO.")
        return cls(
            id=item.id,
            order_id=order_id,
            product_id=item.product_id,
            quantity=item.quantity,
            unit_price=item.unit_price,
            subtotal=item.subtotal,
        )


@dataclass(frozen=True)
class OrderDto:
    id: int
    customer_id: int
    status: OrderStatus
    items: tuple[OrderItemDto, ...]
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, order: Order) -> OrderDto:
        if order.id is None or order.created_at is None or order.updated_at is None:
            raise ValueError("Only a persisted order can be converted to a DTO.")
        return cls(
            id=order.id,
            customer_id=order.customer_id,
            status=order.status,
            items=tuple(OrderItemDto.from_entity(i, order.id) for i in order.items),
            total_amount=order.total_amount,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )
