"""Database behaviour on a temporary, fully migrated SQLite database."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.infrastructure.persistence.database import (
    BEGIN_MODE_OPTION,
    create_session_factory,
)
from app.infrastructure.persistence.models import (
    CustomerModel,
    OrderItemModel,
    OrderModel,
    ProductModel,
)


@pytest.fixture
def session(migrated_engine: Engine) -> Iterator[Session]:
    with create_session_factory(migrated_engine)() as session:
        yield session


def _customer(email: str = "ada@example.com") -> CustomerModel:
    return CustomerModel(first_name="Ada", last_name="Lovelace", email=email)


def _product(price_minor: int = 250) -> ProductModel:
    return ProductModel(name="Pen", price_minor=price_minor)


def _seed_order_with_item(session: Session) -> OrderModel:
    customer, product = _customer(), _product()
    order = OrderModel(customer=customer)
    order.items.append(
        OrderItemModel(
            product=product, quantity=2, unit_price_minor=250, subtotal_minor=500
        )
    )
    session.add(order)
    session.commit()
    return order


def test_foreign_keys_are_enforced_on_every_connection(migrated_engine: Engine) -> None:
    for _ in range(2):
        with migrated_engine.connect() as connection:
            assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_order_must_reference_an_existing_customer(session: Session) -> None:
    session.add(OrderModel(customer_id=999))

    with pytest.raises(IntegrityError):
        session.commit()


def test_order_item_must_reference_existing_order_and_product(session: Session) -> None:
    session.add(
        OrderItemModel(
            order_id=1, product_id=1, quantity=1, unit_price_minor=1, subtotal_minor=1
        )
    )

    with pytest.raises(IntegrityError):
        session.commit()


def test_customer_with_orders_cannot_be_deleted(session: Session) -> None:
    order = _seed_order_with_item(session)

    with pytest.raises(IntegrityError):
        session.execute(
            text("DELETE FROM customers WHERE id = :id"), {"id": order.customer_id}
        )


def test_product_used_by_an_order_item_cannot_be_deleted(session: Session) -> None:
    order = _seed_order_with_item(session)

    with pytest.raises(IntegrityError):
        session.execute(
            text("DELETE FROM products WHERE id = :id"),
            {"id": order.items[0].product_id},
        )


def test_deleting_an_order_deletes_its_items(session: Session) -> None:
    order = _seed_order_with_item(session)

    session.delete(order)
    session.commit()

    assert session.execute(text("SELECT COUNT(*) FROM order_items")).scalar() == 0


def test_customer_email_is_unique_ignoring_case(session: Session) -> None:
    session.add(_customer("Ada@Example.com"))
    session.commit()
    session.add(_customer("ada@example.COM"))

    with pytest.raises(IntegrityError):
        session.commit()


def test_a_product_can_be_in_an_order_only_once(session: Session) -> None:
    order = _seed_order_with_item(session)
    first = order.items[0]
    session.add(
        OrderItemModel(
            order_id=order.id,
            product_id=first.product_id,
            quantity=1,
            unit_price_minor=250,
            subtotal_minor=250,
        )
    )

    with pytest.raises(IntegrityError):
        session.commit()


_ITEM_INSERT = (
    "INSERT INTO order_items "
    "(order_id, product_id, quantity, unit_price_minor, subtotal_minor) "
)


@pytest.fixture
def seeded(session: Session) -> Session:
    """Customer 1, products 1 and 2 and order 1, which already holds product 1.

    Product 2 is free, so a row for it can only be rejected by a check constraint.
    """
    _seed_order_with_item(session)
    session.add(_product())
    session.commit()
    return session


def test_valid_rows_are_accepted(seeded: Session) -> None:
    """Control for the rejection tests below."""
    seeded.execute(text(_ITEM_INSERT + "VALUES (1, 2, 2, 250, 500)"))
    seeded.execute(
        text("INSERT INTO orders (customer_id, status) VALUES (1, 'CONFIRMED')")
    )
    seeded.execute(text("INSERT INTO products (name, price_minor) VALUES ('Min', 1)"))


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO products (name, price_minor) VALUES ('Free', 0)",
        "INSERT INTO products (name, price_minor) VALUES ('Negative', -5)",
        "INSERT INTO orders (customer_id, status) VALUES (1, 'SHIPPED')",
        "INSERT INTO orders (customer_id, total_amount_minor) VALUES (1, -1)",
        _ITEM_INSERT + "VALUES (1, 2, 0, 250, 0)",
        _ITEM_INSERT + "VALUES (1, 2, 2, 0, 0)",
        _ITEM_INSERT + "VALUES (1, 2, 2, 250, 499)",
    ],
    ids=[
        "zero_price",
        "negative_price",
        "invalid_status",
        "negative_total",
        "zero_quantity",
        "zero_unit_price",
        "inconsistent_subtotal",
    ],
)
def test_check_constraints_reject_invalid_rows(seeded: Session, statement: str) -> None:
    with pytest.raises(IntegrityError):
        seeded.execute(text(statement))


def test_new_orders_default_to_a_draft_with_zero_total(session: Session) -> None:
    customer = _customer()
    session.add(customer)
    session.flush()
    order = OrderModel(customer_id=customer.id)
    session.add(order)
    session.commit()
    session.refresh(order)

    assert (order.status, order.total_amount_minor) == ("DRAFT", 0)


def test_an_unknown_begin_mode_is_refused(migrated_engine: Engine) -> None:
    with Session(migrated_engine) as session:
        with pytest.raises(ValueError, match="begin mode"):
            session.connection(execution_options={BEGIN_MODE_OPTION: "EXCLUSIVE"})
