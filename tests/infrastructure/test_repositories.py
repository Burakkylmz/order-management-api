"""Repositories and data mappers on a temporary migrated SQLite database."""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    CustomerHasOrdersError,
    CustomerNotFoundError,
    OrderNotFoundError,
    ProductHasOrderItemsError,
    ProductNotFoundError,
)
from app.domain.entities import Customer, Order, OrderItem, Product
from app.domain.enums import OrderStatus
from app.domain.exceptions import DuplicateOrderItemError
from app.infrastructure.persistence.mappers import order_mapper
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)
from tests.conftest import FakeClock

Factory = SqlAlchemyUnitOfWorkFactory


def _customer(email: str = "ada@example.com") -> Customer:
    return Customer("Ada", "Lovelace", email)


def _product(name: str = "Pen", price: str = "2.50") -> Product:
    return Product(name, Decimal(price))


def _seed(factory: Factory) -> tuple[int, int, int]:
    """Persist one customer and two products. Return their ids."""
    with factory.write() as uow:
        customer = uow.customers.add(_customer())
        pen = uow.products.add(_product("Pen", "2.50"))
        notebook = uow.products.add(_product("Notebook", "19.99"))
        uow.commit()
    assert customer.id and pen.id and notebook.id
    return customer.id, pen.id, notebook.id


def _stored_order(factory: Factory, customer_id: int, *products: Product) -> Order:
    order = Order(customer_id)
    for product in products:
        order.add_item(product, 2)
    with factory.write() as uow:
        saved = uow.orders.add(order)
        uow.commit()
    return saved


# Customers ------------------------------------------------------------------------


def test_customer_crud(uow_factory: Factory, clock: FakeClock) -> None:
    with uow_factory.write() as uow:
        added = uow.customers.add(_customer())
        uow.commit()

    assert added.id is not None
    assert added.created_at == added.updated_at == clock.now

    clock.advance()
    with uow_factory.write() as uow:
        customer = uow.customers.get_by_id(added.id)
        assert customer is not None
        customer.update_profile("Grace", "Hopper", "grace@example.com")
        uow.customers.update(customer)
        uow.commit()

    with uow_factory.read() as uow:
        stored = uow.customers.get_by_id(added.id)
        assert stored is not None
        assert (stored.first_name, stored.last_name, stored.email) == (
            "Grace",
            "Hopper",
            "grace@example.com",
        )
        assert stored.created_at == added.created_at
        assert stored.updated_at == clock.now
        assert uow.customers.get_by_email("grace@example.com") is not None
        assert uow.customers.get_by_email("ada@example.com") is None

    with uow_factory.write() as uow:
        uow.customers.delete(added.id)
        uow.commit()
    with uow_factory.read() as uow:
        assert uow.customers.get_by_id(added.id) is None


def test_database_generates_increasing_identifiers(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        ids = [uow.customers.add(_customer(f"c{n}@example.com")).id for n in range(3)]
        uow.commit()

    assert ids == [1, 2, 3]


def test_customer_list_is_ordered_and_paged(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        for n in range(5):
            uow.customers.add(_customer(f"c{n}@example.com"))
        uow.commit()

    with uow_factory.read() as uow:
        everyone = [c.email for c in uow.customers.list()]
        page = [c.email for c in uow.customers.list(limit=2, offset=1)]

    assert everyone == [f"c{n}@example.com" for n in range(5)]
    assert page == ["c1@example.com", "c2@example.com"]


def test_persisted_entities_cannot_be_added_again(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        saved = uow.customers.add(_customer())

        with pytest.raises(ValueError):
            uow.customers.add(saved)


def test_duplicate_email_is_translated_even_when_the_case_differs(
    uow_factory: Factory,
) -> None:
    with uow_factory.write() as uow:
        uow.customers.add(_customer("Ada@Example.com"))

        with pytest.raises(CustomerEmailAlreadyExistsError):
            uow.customers.add(_customer("ada@example.COM"))


def test_missing_rows_are_reported_by_update_and_delete(uow_factory: Factory) -> None:
    ghost = Customer("No", "Body", "no@example.com", id=99)
    with uow_factory.write() as uow:
        with pytest.raises(CustomerNotFoundError):
            uow.customers.update(ghost)
        with pytest.raises(CustomerNotFoundError):
            uow.customers.delete(99)
        with pytest.raises(ProductNotFoundError):
            uow.products.delete(99)
        with pytest.raises(OrderNotFoundError):
            uow.orders.delete(99)


def test_customer_with_orders_cannot_be_deleted(uow_factory: Factory) -> None:
    customer_id, *_ = _seed(uow_factory)
    _stored_order(uow_factory, customer_id)

    with uow_factory.write() as uow:
        assert uow.customers.has_orders(customer_id)
        with pytest.raises(CustomerHasOrdersError):
            uow.customers.delete(customer_id)


# Products ---------------------------------------------------------------------------


def test_product_crud_keeps_exact_prices(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        added = uow.products.add(
            Product("Gold", Decimal("999999.99"), description="Shiny", is_active=False)
        )
        uow.commit()

    with uow_factory.write() as uow:
        assert added.id is not None
        product = uow.products.get_by_id(added.id)
        assert product is not None
        assert product.price == Decimal("999999.99")
        assert (product.description, product.is_active) == ("Shiny", False)
        product.update_details("Silver", None)
        product.change_price(Decimal("0.01"))
        product.set_active(True)
        uow.products.update(product)
        uow.commit()

    with uow_factory.read() as uow:
        stored = uow.products.get_by_id(added.id)
        assert stored is not None
        assert (stored.name, stored.description, stored.price, stored.is_active) == (
            "Silver",
            None,
            Decimal("0.01"),
            True,
        )
        assert [p.id for p in uow.products.list()] == [added.id]


def test_product_used_by_an_order_item_cannot_be_deleted(uow_factory: Factory) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    _stored_order(uow_factory, customer_id, pen)

    with uow_factory.write() as uow:
        assert uow.products.has_order_items(pen_id)
        with pytest.raises(ProductHasOrderItemsError):
            uow.products.delete(pen_id)


# Orders -----------------------------------------------------------------------------


def test_order_aggregate_round_trip(uow_factory: Factory, clock: FakeClock) -> None:
    customer_id, pen_id, notebook_id = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
        notebook = uow.products.get_by_id(notebook_id)
    assert pen is not None and notebook is not None

    saved = _stored_order(uow_factory, customer_id, pen, notebook)

    with uow_factory.read() as uow:
        loaded = uow.orders.get_by_id(saved.id or 0)
    assert loaded is not None
    assert loaded.status is OrderStatus.DRAFT
    assert loaded.customer_id == customer_id
    assert loaded.total_amount == Decimal("44.98")  # 2 * 2.50 + 2 * 19.99
    assert [(i.product_id, i.quantity, i.unit_price) for i in loaded.items] == [
        (pen_id, 2, Decimal("2.50")),
        (notebook_id, 2, Decimal("19.99")),
    ]
    assert all(item.id is not None for item in loaded.items)
    assert loaded.created_at == loaded.updated_at == clock.now


def test_existing_items_keep_their_identifiers_across_updates(
    uow_factory: Factory,
) -> None:
    customer_id, pen_id, notebook_id = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
        notebook = uow.products.get_by_id(notebook_id)
    assert pen is not None and notebook is not None
    stored = _stored_order(uow_factory, customer_id, pen)
    pen_item_id = stored.items[0].id

    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.update_item_quantity(pen_id, 7)
        after_quantity = uow.orders.update(order)
        order.add_item(notebook, 1)
        after_add = uow.orders.update(order)
        uow.commit()

    assert after_quantity.items[0].id == pen_item_id
    assert after_add.items[0].id == pen_item_id
    assert after_add.items[0].quantity == 7
    assert after_add.items[1].id is not None
    assert after_add.items[1].id != pen_item_id

    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.remove_item(notebook_id)
        after_removal = uow.orders.update(order)
        uow.commit()

    assert [i.id for i in after_removal.items] == [pen_item_id]


def test_a_removed_product_can_be_added_again_in_the_same_update(
    uow_factory: Factory,
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)

    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.remove_item(pen_id)
        order.add_item(pen, 5)
        saved = uow.orders.update(order)
        uow.commit()

    assert [(i.product_id, i.quantity) for i in saved.items] == [(pen_id, 5)]


def test_item_prices_are_historical_snapshots(uow_factory: Factory) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)

    with uow_factory.write() as uow:
        product = uow.products.get_by_id(pen_id)
        assert product is not None
        product.change_price(Decimal("99.00"))
        uow.products.update(product)
        uow.commit()

    with uow_factory.read() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        assert order.items[0].unit_price == Decimal("2.50")
        assert order.total_amount == Decimal("5.00")


def test_deleting_an_order_deletes_its_items(uow_factory: Factory) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)

    with uow_factory.write() as uow:
        uow.orders.delete(stored.id or 0)
        uow.commit()

    with uow_factory.read() as uow:
        assert uow.orders.get_by_id(stored.id or 0) is None
        assert uow.orders.list() == []


def test_money_is_stored_as_integer_minor_units(
    uow_factory: Factory, migrated_engine: Engine
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    _stored_order(uow_factory, customer_id, pen)

    with migrated_engine.connect() as connection:
        price = connection.execute(
            text("SELECT price_minor FROM products WHERE id = 1")
        )
        item = connection.execute(
            text("SELECT unit_price_minor, subtotal_minor FROM order_items")
        )
        total = connection.execute(text("SELECT total_amount_minor FROM orders"))
        assert price.scalar_one() == 250
        assert tuple(item.one()) == (250, 500)
        assert total.scalar_one() == 500


# Timestamps -------------------------------------------------------------------------


def test_timestamps_are_utc_aware_when_read_and_naive_when_stored(
    uow_factory: Factory, migrated_engine: Engine
) -> None:
    with uow_factory.write() as uow:
        saved = uow.customers.add(_customer())
        uow.commit()

    assert saved.created_at is not None
    assert saved.created_at.utcoffset() == timedelta(0)
    with migrated_engine.connect() as connection:
        raw = connection.execute(text("SELECT created_at FROM customers")).scalar_one()
    assert raw == "2026-01-01 12:00:00.000000"


def test_a_no_op_update_keeps_updated_at(
    uow_factory: Factory, clock: FakeClock
) -> None:
    with uow_factory.write() as uow:
        saved = uow.customers.add(_customer())
        uow.commit()
    clock.advance()

    with uow_factory.write() as uow:
        customer = uow.customers.get_by_id(saved.id or 0)
        assert customer is not None
        customer.update_profile("Ada", "Lovelace", "ada@example.com")  # same values
        result = uow.customers.update(customer)
        uow.commit()

    assert result.updated_at == saved.updated_at


def test_changing_an_item_updates_the_order_timestamp(
    uow_factory: Factory, clock: FakeClock
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)
    created = clock.now

    clock.advance()
    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.update_item_quantity(pen_id, 9)
        changed = uow.orders.update(order)
        uow.commit()
    assert (changed.created_at, changed.updated_at) == (created, clock.now)

    clock.advance()
    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.update_item_quantity(pen_id, 9)  # same quantity: nothing changes
        unchanged = uow.orders.update(order)
        uow.commit()
    assert unchanged.updated_at == changed.updated_at


def test_removing_an_item_updates_the_order_timestamp(
    uow_factory: Factory, clock: FakeClock
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)

    clock.advance()
    with uow_factory.write() as uow:
        order = uow.orders.get_by_id(stored.id or 0)
        assert order is not None
        order.remove_item(pen_id)
        result = uow.orders.update(order)
        uow.commit()

    assert result.updated_at == clock.now
    assert result.created_at == stored.created_at


def test_a_failed_transaction_leaves_timestamps_untouched(
    uow_factory: Factory, clock: FakeClock
) -> None:
    with uow_factory.write() as uow:
        saved = uow.products.add(_product())
        uow.commit()
    clock.advance()

    with pytest.raises(RuntimeError):
        with uow_factory.write() as uow:
            product = uow.products.get_by_id(saved.id or 0)
            assert product is not None
            product.update_details("Changed", None)
            uow.products.update(product)
            raise RuntimeError("boom")  # before the commit

    with uow_factory.read() as uow:
        stored = uow.products.get_by_id(saved.id or 0)
    assert stored is not None
    assert (stored.name, stored.updated_at) == ("Pen", saved.updated_at)


def test_a_database_level_duplicate_item_is_translated_and_rolled_back(
    uow_factory: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The domain prevents duplicates, so the database check is a safety net.

    A stale aggregate that does not know the stored item, together with a mapper
    that fails to remove that row, is the only way to reach the constraint.
    """
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)
    stale = Order(
        customer_id,
        id=stored.id,
        created_at=stored.created_at,
        updated_at=stored.updated_at,
    )
    stale.add_item(pen, 1)
    monkeypatch.setattr(order_mapper, "remove_dropped_items", lambda *_: False)

    with pytest.raises(DuplicateOrderItemError):
        with uow_factory.write() as uow:
            uow.orders.update(stale)
            uow.commit()

    assert stored.id is not None
    with uow_factory.read() as uow:
        after = uow.orders.get_by_id(stored.id)
    assert after is not None
    assert [(i.id, i.quantity) for i in after.items] == [
        (i.id, i.quantity) for i in stored.items
    ]
    assert after.updated_at == stored.updated_at


def test_other_integrity_errors_are_not_translated(uow_factory: Factory) -> None:
    """An order for a missing customer breaks a foreign key, not the item rule."""
    with pytest.raises(IntegrityError):
        with uow_factory.write() as uow:
            uow.orders.add(Order(999))
            uow.commit()

    with uow_factory.read() as uow:
        assert uow.orders.list() == []


def test_repositories_refuse_entities_in_the_wrong_persistence_state(
    uow_factory: Factory,
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.write() as uow:
        stored = {
            "customers": uow.customers.get_by_id(customer_id),
            "products": uow.products.get_by_id(pen_id),
        }
        fresh = {
            "customers": _customer("new@example.com"),
            "products": _product("Ink"),
            "orders": Order(customer_id),
        }
        for name in ("customers", "products"):
            repository = getattr(uow, name)
            with pytest.raises(ValueError, match="already persisted"):
                repository.add(stored[name])
        for name in ("customers", "products", "orders"):
            with pytest.raises(ValueError, match="not persisted"):
                getattr(uow, name).update(fresh[name])
        order = uow.orders.add(Order(customer_id))
        with pytest.raises(ValueError, match="already persisted"):
            uow.orders.add(order)


def test_an_item_the_order_does_not_hold_is_refused_and_nothing_changes(
    uow_factory: Factory,
) -> None:
    customer_id, pen_id, _ = _seed(uow_factory)
    with uow_factory.read() as uow:
        pen = uow.products.get_by_id(pen_id)
    assert pen is not None
    stored = _stored_order(uow_factory, customer_id, pen)
    foreign = OrderItem(product_id=pen_id, quantity=1, unit_price=pen.price, id=9999)
    stale = Order(customer_id, id=stored.id, items=[foreign])

    with pytest.raises(ValueError, match="not part of order"):
        with uow_factory.write() as uow:
            uow.orders.update(stale)
            uow.commit()

    assert stored.id is not None
    with uow_factory.read() as uow:
        after = uow.orders.get_by_id(stored.id)
    assert after is not None
    assert [i.id for i in after.items] == [i.id for i in stored.items]
