"""Hard safety limits (DEC-047): price, quantity and distinct items per order."""

from decimal import Decimal

import pytest

from app.domain.entities import Order, OrderItem, Product
from app.domain.exceptions import (
    BusinessLimitExceededError,
    DomainValidationError,
    DuplicateOrderItemError,
)
from app.domain.validation import MAX_ORDER_ITEMS, MAX_PRICE, MAX_QUANTITY


def test_limits_have_the_approved_values() -> None:
    assert MAX_PRICE == Decimal("999999.99")
    assert MAX_QUANTITY == 10_000
    assert MAX_ORDER_ITEMS == 100


def test_maximum_price_is_accepted() -> None:
    assert Product("Gold", Decimal("999999.99")).price == Decimal("999999.99")


@pytest.mark.parametrize("price", [Decimal("1000000.00"), Decimal("999999.991")])
def test_price_above_the_maximum_is_rejected_not_corrected(price: Decimal) -> None:
    with pytest.raises(DomainValidationError):
        Product("Gold", price)


def test_price_above_the_maximum_is_a_limit_violation() -> None:
    with pytest.raises(BusinessLimitExceededError):
        Product("Gold", Decimal("1000000.00"))


def test_price_change_above_the_maximum_keeps_the_current_price() -> None:
    product = Product("Gold", Decimal("10.00"))

    with pytest.raises(BusinessLimitExceededError):
        product.change_price(Decimal("1000000.00"))

    assert product.price == Decimal("10.00")


def test_maximum_quantity_is_accepted() -> None:
    item = OrderItem(product_id=1, quantity=10_000, unit_price=Decimal("1.00"))

    assert item.subtotal == Decimal("10000.00")


def test_quantity_above_the_maximum_is_a_limit_violation() -> None:
    with pytest.raises(BusinessLimitExceededError):
        OrderItem(product_id=1, quantity=10_001, unit_price=Decimal("1.00"))


def test_quantity_update_above_the_maximum_keeps_the_item() -> None:
    order = Order(customer_id=1)
    order.add_item(Product("Pen", Decimal("2.00"), id=1), 5)

    with pytest.raises(BusinessLimitExceededError):
        order.update_item_quantity(1, 10_001)

    assert order.items[0].quantity == 5


def _order_with_items(count: int) -> Order:
    order = Order(customer_id=1)
    for product_id in range(1, count + 1):
        order.add_item(Product(f"P{product_id}", Decimal("1.00"), id=product_id), 1)
    return order


def test_an_order_can_hold_one_hundred_distinct_items() -> None:
    order = _order_with_items(100)

    assert len(order.items) == 100


def test_the_101st_distinct_item_is_rejected() -> None:
    order = _order_with_items(100)

    with pytest.raises(BusinessLimitExceededError):
        order.add_item(Product("One too many", Decimal("1.00"), id=101), 1)

    assert len(order.items) == 100


def test_a_duplicate_is_reported_as_a_duplicate_even_at_the_item_limit() -> None:
    order = _order_with_items(100)

    with pytest.raises(DuplicateOrderItemError):
        order.add_item(Product("P1", Decimal("1.00"), id=1), 1)


def test_the_largest_possible_total_is_exact() -> None:
    order = Order(customer_id=1)
    for product_id in range(1, 101):
        product = Product(f"P{product_id}", MAX_PRICE, id=product_id)
        order.add_item(product, MAX_QUANTITY)

    assert order.total_amount == Decimal("999999990000.00")
