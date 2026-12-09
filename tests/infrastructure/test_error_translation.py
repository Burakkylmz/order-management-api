"""The recognizers are checked against the real errors SQLite raises."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.infrastructure.persistence.database import create_session_factory
from app.infrastructure.persistence.error_translation import (
    is_customer_email_conflict,
    is_duplicate_order_item,
    is_foreign_key_violation,
)
from app.infrastructure.persistence.models import (
    CustomerModel,
    OrderItemModel,
    OrderModel,
    ProductModel,
)

SECRET_EMAIL = "secret-value@example.com"


@pytest.fixture
def session(migrated_engine: Engine) -> Iterator[Session]:
    with create_session_factory(migrated_engine)() as session:
        yield session


def _item(**values: int) -> OrderItemModel:
    defaults = {"quantity": 1, "unit_price_minor": 250, "subtotal_minor": 250}
    return OrderItemModel(**{**defaults, **values})


def _seed(session: Session) -> OrderModel:
    customer = CustomerModel(first_name="Ada", last_name="Lovelace", email=SECRET_EMAIL)
    order = OrderModel(customer=customer)
    order.items.append(_item(product=ProductModel(name="Pen", price_minor=250)))
    session.add(order)
    session.commit()
    return order


def _error_of(session: Session, row: object) -> IntegrityError:
    session.add(row)
    with pytest.raises(IntegrityError) as caught:
        session.flush()
    session.rollback()
    return caught.value


def _classify(error: IntegrityError) -> tuple[bool, bool, bool]:
    return (
        is_duplicate_order_item(error),
        is_customer_email_conflict(error),
        is_foreign_key_violation(error),
    )


def test_a_duplicate_order_item_is_recognized_and_nothing_else_is(
    session: Session,
) -> None:
    order = _seed(session)
    pen_id = order.items[0].product_id

    error = _error_of(session, _item(order_id=order.id, product_id=pen_id))

    assert _classify(error) == (True, False, False)


def test_a_duplicate_email_is_not_mistaken_for_a_duplicate_item(
    session: Session,
) -> None:
    _seed(session)

    error = _error_of(
        session,
        CustomerModel(first_name="Eve", last_name="X", email=SECRET_EMAIL.upper()),
    )

    assert _classify(error) == (False, True, False)


def test_a_missing_reference_is_not_mistaken_for_a_duplicate_item(
    session: Session,
) -> None:
    order = _seed(session)

    error = _error_of(session, _item(order_id=order.id, product_id=999))

    assert _classify(error) == (False, False, True)


def test_a_check_violation_is_recognized_as_nothing(session: Session) -> None:
    order = _seed(session)
    other = ProductModel(name="Ink", price_minor=100)

    error = _error_of(
        session, _item(order_id=order.id, product=other, quantity=0, subtotal_minor=0)
    )

    assert _classify(error) == (False, False, False)


def test_error_messages_do_not_contain_bound_values(session: Session) -> None:
    """The engine hides parameters, so an email cannot leak through an error."""
    _seed(session)

    error = _error_of(
        session,
        CustomerModel(first_name="Eve", last_name="X", email=SECRET_EMAIL.upper()),
    )

    assert "SECRET-VALUE" not in str(error).upper()
    assert "[parameters:" not in str(error)
