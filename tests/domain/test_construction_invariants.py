"""Rules that protect an aggregate when it is restored or built from raw values."""

from decimal import Decimal

import pytest

from app.domain.entities import Customer, Order, OrderItem, Product
from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    DomainValidationError,
    DuplicateOrderItemError,
    OrderItemLimitExceededError,
)
from app.domain.validation import MAX_ORDER_ITEMS


def _item(product_id: int) -> OrderItem:
    return OrderItem(product_id=product_id, quantity=1, unit_price=Decimal("1.00"))


def test_an_order_needs_a_real_status() -> None:
    with pytest.raises(DomainValidationError):
        Order(1, status="DRAFT")  # type: ignore[arg-type]


def test_a_restored_order_cannot_hold_a_product_twice() -> None:
    with pytest.raises(DuplicateOrderItemError):
        Order(1, items=[_item(7), _item(7)])


def test_a_restored_order_cannot_exceed_the_item_limit() -> None:
    items = [_item(n) for n in range(1, MAX_ORDER_ITEMS + 2)]

    with pytest.raises(OrderItemLimitExceededError):
        Order(1, items=items)

    assert len(Order(1, items=items[:-1]).items) == MAX_ORDER_ITEMS


def test_a_confirmed_order_cannot_be_restored_without_items() -> None:
    with pytest.raises(DomainValidationError):
        Order(1, status=OrderStatus.CONFIRMED)


@pytest.mark.parametrize("value", [1, "yes", None])
def test_product_availability_must_be_a_boolean(value: object) -> None:
    with pytest.raises(DomainValidationError):
        Product("Pen", Decimal("1.00"), is_active=value)  # type: ignore[arg-type]


def test_text_values_must_be_strings() -> None:
    with pytest.raises(DomainValidationError):
        Customer(5, "Lovelace", "ada@example.com")  # type: ignore[arg-type]
    with pytest.raises(DomainValidationError):
        Product("Pen", Decimal("1.00"), description=5)  # type: ignore[arg-type]
