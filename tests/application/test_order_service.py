from collections.abc import Callable
from decimal import Decimal
from typing import NamedTuple

import pytest

from app.application.dto.order_dto import OrderDto
from app.application.exceptions import (
    CustomerNotFoundError,
    ItemNotFoundInOrderError,
    OrderNotFoundError,
    ProductInactiveError,
    ProductNotFoundError,
)
from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.domain.entities import Order, Product
from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    BusinessLimitExceededError,
    DomainValidationError,
    DuplicateOrderItemError,
    OrderAlreadyConfirmedError,
    OrderHasNoItemsError,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)
from tests.conftest import FakeClock


class World(NamedTuple):
    customer_id: int
    pen_id: int  # 2.50 TRY
    notebook_id: int  # 19.99 TRY


@pytest.fixture
def world(customers: CustomerService, products: ProductService) -> World:
    customer = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    pen = products.create_product("Pen", Decimal("2.50"))
    notebook = products.create_product("Notebook", Decimal("19.99"))
    return World(customer.id, pen.id, notebook.id)


@pytest.fixture
def draft(orders: OrderService, world: World) -> OrderDto:
    return orders.create_order(world.customer_id)


# Orders ---------------------------------------------------------------------------


def test_create_order_starts_as_an_empty_draft(
    orders: OrderService, world: World
) -> None:
    order = orders.create_order(world.customer_id)

    assert order.id == 1
    assert (order.status, order.items, order.total_amount) == (
        OrderStatus.DRAFT,
        (),
        Decimal("0.00"),
    )


def test_create_order_requires_an_existing_customer(orders: OrderService) -> None:
    with pytest.raises(CustomerNotFoundError):
        orders.create_order(99)

    assert orders.list_orders() == []


def test_get_and_list_orders_include_items(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    orders.add_item(draft.id, world.pen_id, 2)
    second = orders.create_order(world.customer_id)

    assert [len(o.items) for o in orders.list_orders()] == [1, 0]
    assert orders.get_order(draft.id).total_amount == Decimal("5.00")
    assert [o.id for o in orders.list_orders(limit=1, offset=1)] == [second.id]


def test_unknown_order_is_reported(orders: OrderService) -> None:
    with pytest.raises(OrderNotFoundError):
        orders.get_order(5)


def test_change_order_customer(
    orders: OrderService, customers: CustomerService, draft: OrderDto, clock: FakeClock
) -> None:
    other = customers.create_customer("Grace", "Hopper", "grace@example.com")
    clock.advance()

    updated = orders.change_order_customer(draft.id, other.id)

    assert updated.customer_id == other.id
    assert updated.updated_at == clock.now


def test_change_order_customer_requires_an_existing_customer(
    orders: OrderService, draft: OrderDto
) -> None:
    with pytest.raises(CustomerNotFoundError):
        orders.change_order_customer(draft.id, 99)

    assert orders.get_order(draft.id).customer_id == draft.customer_id


def test_delete_draft_order_removes_its_items(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    orders.add_item(draft.id, world.pen_id, 1)

    orders.delete_order(draft.id)

    with pytest.raises(OrderNotFoundError):
        orders.get_order(draft.id)


def test_delete_of_unknown_order_is_reported(orders: OrderService) -> None:
    with pytest.raises(OrderNotFoundError):
        orders.delete_order(5)


# Items ------------------------------------------------------------------------------


def test_add_item_captures_the_current_price(
    orders: OrderService, products: ProductService, world: World, draft: OrderDto
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 3)
    products.update_product(world.pen_id, "Pen", Decimal("99.00"))

    assert (item.order_id, item.quantity, item.unit_price, item.subtotal) == (
        draft.id,
        3,
        Decimal("2.50"),
        Decimal("7.50"),
    )
    stored = orders.get_item(draft.id, item.id)
    assert stored.unit_price == Decimal("2.50")
    assert orders.get_order(draft.id).total_amount == Decimal("7.50")


def test_order_total_is_the_sum_of_all_items(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    orders.add_item(draft.id, world.pen_id, 2)
    orders.add_item(draft.id, world.notebook_id, 3)

    order = orders.get_order(draft.id)

    assert order.total_amount == Decimal("64.97")
    assert [i.product_id for i in orders.list_items(draft.id)] == [
        world.pen_id,
        world.notebook_id,
    ]


def test_an_inactive_product_cannot_be_added(
    orders: OrderService, products: ProductService, world: World, draft: OrderDto
) -> None:
    products.set_availability(world.pen_id, False)

    with pytest.raises(ProductInactiveError):
        orders.add_item(draft.id, world.pen_id, 1)

    assert orders.list_items(draft.id) == []


def test_deactivating_a_product_keeps_existing_items(
    orders: OrderService,
    products: ProductService,
    world: World,
    draft: OrderDto,
    clock: FakeClock,
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 2)
    before = orders.get_order(draft.id)
    clock.advance()

    products.set_availability(world.pen_id, False)

    after = orders.get_order(draft.id)
    assert after == before  # items, total and the order timestamp are untouched
    assert orders.get_item(draft.id, item.id) == item
    # Existing items can still be changed; only adding the product is refused.
    assert orders.update_item_quantity(draft.id, item.id, 4).quantity == 4


def test_unknown_product_and_order_are_reported_when_adding(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    with pytest.raises(ProductNotFoundError):
        orders.add_item(draft.id, 99, 1)
    with pytest.raises(OrderNotFoundError):
        orders.add_item(99, world.pen_id, 1)


def test_the_same_product_cannot_be_added_twice(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    orders.add_item(draft.id, world.pen_id, 1)

    with pytest.raises(DuplicateOrderItemError):
        orders.add_item(draft.id, world.pen_id, 5)

    assert [i.quantity for i in orders.list_items(draft.id)] == [1]


@pytest.mark.parametrize(
    ("quantity", "error"),
    [
        (0, DomainValidationError),
        (-3, DomainValidationError),
        (10_001, BusinessLimitExceededError),
    ],
)
def test_invalid_quantities_are_rejected_and_nothing_is_saved(
    orders: OrderService,
    world: World,
    draft: OrderDto,
    quantity: int,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        orders.add_item(draft.id, world.pen_id, quantity)

    assert orders.list_items(draft.id) == []
    assert orders.get_order(draft.id).updated_at == draft.updated_at


def test_the_maximum_quantity_is_accepted(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 10_000)

    assert item.subtotal == Decimal("25000.00")


def test_the_101st_distinct_item_is_rejected(
    orders: OrderService,
    world: World,
    uow_factory: SqlAlchemyUnitOfWorkFactory,
) -> None:
    with uow_factory.write() as uow:
        full = Order(world.customer_id)
        for n in range(100):
            product = uow.products.add(Product(f"Bulk {n}", Decimal("1.00")))
            full.add_item(product, 1)
        saved = uow.orders.add(full)
        uow.commit()
    assert saved.id is not None

    with pytest.raises(BusinessLimitExceededError):
        orders.add_item(saved.id, world.pen_id, 1)

    assert len(orders.list_items(saved.id)) == 100


def test_update_item_quantity_keeps_the_item_and_its_price(
    orders: OrderService,
    products: ProductService,
    world: World,
    draft: OrderDto,
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 1)
    products.update_product(world.pen_id, "Pen", Decimal("50.00"))

    updated = orders.update_item_quantity(draft.id, item.id, 4)

    assert updated.id == item.id
    assert (updated.unit_price, updated.subtotal) == (Decimal("2.50"), Decimal("10.00"))
    assert orders.get_order(draft.id).total_amount == Decimal("10.00")


def test_remove_item_updates_the_total(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    pen = orders.add_item(draft.id, world.pen_id, 2)
    notebook = orders.add_item(draft.id, world.notebook_id, 1)

    orders.remove_item(draft.id, pen.id)

    assert [i.id for i in orders.list_items(draft.id)] == [notebook.id]
    assert orders.get_order(draft.id).total_amount == Decimal("19.99")


def test_an_item_of_another_order_is_not_found_through_this_order(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    own = orders.add_item(draft.id, world.notebook_id, 1)  # the order is not empty
    other = orders.create_order(world.customer_id)
    foreign = orders.add_item(other.id, world.pen_id, 2)

    with pytest.raises(ItemNotFoundInOrderError):
        orders.get_item(draft.id, foreign.id)
    with pytest.raises(ItemNotFoundInOrderError):
        orders.update_item_quantity(draft.id, foreign.id, 9)
    with pytest.raises(ItemNotFoundInOrderError):
        orders.remove_item(draft.id, foreign.id)

    assert orders.get_item(other.id, foreign.id) == foreign  # untouched
    assert orders.list_items(draft.id) == [own]


def test_unknown_item_is_reported(
    orders: OrderService, world: World, draft: OrderDto
) -> None:
    own = orders.add_item(draft.id, world.pen_id, 1)

    with pytest.raises(ItemNotFoundInOrderError):
        orders.get_item(draft.id, own.id + 1000)
    assert orders.list_items(draft.id) == [own]


# Confirmation and protection -------------------------------------------------------


def test_confirm_order(
    orders: OrderService, world: World, draft: OrderDto, clock: FakeClock
) -> None:
    orders.add_item(draft.id, world.pen_id, 1)
    clock.advance()

    confirmed = orders.confirm_order(draft.id)

    assert confirmed.status is OrderStatus.CONFIRMED
    assert confirmed.updated_at == clock.now
    assert orders.get_order(draft.id).status is OrderStatus.CONFIRMED


def test_an_empty_order_cannot_be_confirmed(
    orders: OrderService, draft: OrderDto
) -> None:
    with pytest.raises(OrderHasNoItemsError):
        orders.confirm_order(draft.id)

    assert orders.get_order(draft.id).status is OrderStatus.DRAFT


def test_a_confirmed_order_cannot_be_modified_or_deleted(
    orders: OrderService, customers: CustomerService, world: World, draft: OrderDto
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 2)
    confirmed = orders.confirm_order(draft.id)
    other = customers.create_customer("Grace", "Hopper", "grace@example.com")

    operations: list[Callable[[], object]] = [
        lambda: orders.add_item(draft.id, world.notebook_id, 1),
        lambda: orders.update_item_quantity(draft.id, item.id, 5),
        lambda: orders.remove_item(draft.id, item.id),
        lambda: orders.change_order_customer(draft.id, other.id),
        lambda: orders.delete_order(draft.id),
        lambda: orders.confirm_order(draft.id),
    ]
    for operation in operations:
        with pytest.raises(OrderAlreadyConfirmedError):
            operation()

    assert orders.get_order(draft.id) == confirmed


# Timestamps -------------------------------------------------------------------------


def test_item_changes_move_the_order_timestamp(
    orders: OrderService, world: World, draft: OrderDto, clock: FakeClock
) -> None:
    clock.advance()
    item = orders.add_item(draft.id, world.pen_id, 1)
    assert orders.get_order(draft.id).updated_at == clock.now

    clock.advance()
    orders.update_item_quantity(draft.id, item.id, 2)
    assert orders.get_order(draft.id).updated_at == clock.now

    clock.advance()
    orders.remove_item(draft.id, item.id)
    order = orders.get_order(draft.id)
    assert order.updated_at == clock.now
    assert order.created_at == draft.created_at


def test_a_no_op_item_update_keeps_the_order_timestamp(
    orders: OrderService, world: World, draft: OrderDto, clock: FakeClock
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 3)
    stamp = orders.get_order(draft.id).updated_at
    clock.advance()

    orders.update_item_quantity(draft.id, item.id, 3)  # same quantity

    assert orders.get_order(draft.id).updated_at == stamp


def test_rejected_operations_keep_the_order_timestamp(
    orders: OrderService, world: World, draft: OrderDto, clock: FakeClock
) -> None:
    item = orders.add_item(draft.id, world.pen_id, 1)
    stamp = orders.get_order(draft.id).updated_at
    clock.advance()

    with pytest.raises(DuplicateOrderItemError):
        orders.add_item(draft.id, world.pen_id, 1)
    with pytest.raises(BusinessLimitExceededError):
        orders.update_item_quantity(draft.id, item.id, 10_001)
    with pytest.raises(OrderHasNoItemsError):
        orders.confirm_order(orders.create_order(world.customer_id).id)

    assert orders.get_order(draft.id).updated_at == stamp
