from collections.abc import Callable
from decimal import Decimal

import pytest

from app.domain.entities import Order, Product
from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    DomainValidationError,
    DuplicateOrderItemError,
    OrderAlreadyConfirmedError,
    OrderHasNoItemsError,
    OrderItemNotFoundError,
)


@pytest.fixture
def pen() -> Product:
    return Product("Pen", Decimal("2.50"), id=1)


@pytest.fixture
def notebook() -> Product:
    return Product("Notebook", Decimal("19.99"), id=2)


@pytest.fixture
def order() -> Order:
    return Order(customer_id=10)


def test_new_order_is_an_empty_draft_with_zero_total(order: Order) -> None:
    assert order.status is OrderStatus.DRAFT
    assert order.items == ()
    assert order.total_amount == Decimal("0.00")


def test_added_item_captures_the_current_product_price(
    order: Order, pen: Product
) -> None:
    item = order.add_item(pen, 2)

    pen.change_price(Decimal("9.99"))

    assert order.items == (item,)
    assert item.unit_price == Decimal("2.50")
    assert order.items[0].subtotal == Decimal("5.00")


def test_total_is_the_sum_of_item_subtotals(
    order: Order, pen: Product, notebook: Product
) -> None:
    order.add_item(pen, 2)
    order.add_item(notebook, 3)

    assert order.total_amount == Decimal("64.97")
    assert order.calculate_total() == Decimal("64.97")


def test_adding_the_same_product_twice_is_rejected(order: Order, pen: Product) -> None:
    order.add_item(pen, 1)

    with pytest.raises(DuplicateOrderItemError):
        order.add_item(pen, 5)

    assert [item.quantity for item in order.items] == [1]


def test_adding_an_unpersisted_product_is_rejected(order: Order) -> None:
    with pytest.raises(DomainValidationError):
        order.add_item(Product("Unsaved", Decimal("1.00")), 1)


def test_invalid_quantity_does_not_change_the_order(order: Order, pen: Product) -> None:
    with pytest.raises(DomainValidationError):
        order.add_item(pen, 0)

    assert order.items == ()


def test_quantity_update_recalculates_the_total_and_keeps_the_price(
    order: Order, pen: Product
) -> None:
    order.add_item(pen, 1)
    pen.change_price(Decimal("100.00"))

    updated = order.update_item_quantity(pen.id or 0, 4)

    assert updated.unit_price == Decimal("2.50")
    assert order.total_amount == Decimal("10.00")


def test_invalid_quantity_update_keeps_the_item(order: Order, pen: Product) -> None:
    order.add_item(pen, 2)

    with pytest.raises(DomainValidationError):
        order.update_item_quantity(1, 0)

    assert order.items[0].quantity == 2


def test_removing_an_item_updates_the_total(
    order: Order, pen: Product, notebook: Product
) -> None:
    order.add_item(pen, 2)
    order.add_item(notebook, 1)

    order.remove_item(1)

    assert [item.product_id for item in order.items] == [2]
    assert order.total_amount == Decimal("19.99")


@pytest.mark.parametrize("operation", ["update", "remove"])
def test_unknown_item_is_reported(order: Order, operation: str) -> None:
    with pytest.raises(OrderItemNotFoundError):
        if operation == "update":
            order.update_item_quantity(99, 1)
        else:
            order.remove_item(99)


def test_items_cannot_be_changed_through_the_returned_collection(
    order: Order, pen: Product
) -> None:
    order.add_item(pen, 1)

    assert isinstance(order.items, tuple)


def test_confirming_a_non_empty_order_marks_it_confirmed(
    order: Order, pen: Product
) -> None:
    order.add_item(pen, 1)

    order.confirm()

    assert order.status is OrderStatus.CONFIRMED


def test_an_empty_order_cannot_be_confirmed(order: Order) -> None:
    with pytest.raises(OrderHasNoItemsError):
        order.confirm()

    assert order.status is OrderStatus.DRAFT


@pytest.mark.parametrize(
    "operation",
    [
        lambda order, product: order.add_item(
            Product("Other", Decimal("1.00"), id=3), 1
        ),
        lambda order, product: order.update_item_quantity(1, 5),
        lambda order, product: order.remove_item(1),
        lambda order, product: order.change_customer(11),
        lambda order, product: order.confirm(),
    ],
    ids=[
        "add_item",
        "update_item_quantity",
        "remove_item",
        "change_customer",
        "confirm_again",
    ],
)
def test_a_confirmed_order_cannot_be_modified(
    order: Order, pen: Product, operation: Callable[[Order, Product], object]
) -> None:
    order.add_item(pen, 2)
    order.confirm()

    with pytest.raises(OrderAlreadyConfirmedError):
        operation(order, pen)

    assert order.customer_id == 10
    assert [(item.product_id, item.quantity) for item in order.items] == [(1, 2)]
    assert order.status is OrderStatus.CONFIRMED


def test_customer_can_be_changed_while_draft(order: Order) -> None:
    order.change_customer(11)

    assert order.customer_id == 11


def test_invalid_customer_id_is_rejected(order: Order) -> None:
    with pytest.raises(DomainValidationError):
        order.change_customer(0)
