"""Order confirmation and item changes from two independent database connections.

Each side has its own engine, so SQLite itself arbitrates between them. The first
side holds the write lock while the second one is already waiting for it. This
makes the order of events certain, so the test cannot be flaky.
"""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from sqlalchemy import Engine

from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.domain.enums import OrderStatus
from app.domain.exceptions import OrderAlreadyConfirmedError
from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)


@pytest.fixture
def second_engine(migrated_engine: Engine, database_url: str) -> Iterator[Engine]:
    """A second, independent connection pool to the same database file."""
    engine = create_db_engine(DatabaseSettings(url=database_url))
    yield engine
    engine.dispose()


def _factory(engine: Engine) -> SqlAlchemyUnitOfWorkFactory:
    return SqlAlchemyUnitOfWorkFactory(create_session_factory(engine))


@pytest.mark.parametrize("first", ["confirm", "modify"])
def test_confirmation_and_item_changes_are_serialized_across_connections(
    first: str, migrated_engine: Engine, second_engine: Engine
) -> None:
    factory_a, factory_b = _factory(migrated_engine), _factory(second_engine)
    customer = CustomerService(factory_a).create_customer("A", "B", "a@example.com")
    product = ProductService(factory_a).create_product("Pen", Decimal("2.50"))
    orders_a, orders_b = OrderService(factory_a), OrderService(factory_b)
    order = orders_a.create_order(customer.id)
    item = orders_a.add_item(order.id, product.id, 1)

    def second_operation() -> object:
        """Runs on the other connection. It can only start after the first commits."""
        if first == "confirm":
            return orders_b.update_item_quantity(order.id, item.id, 5)
        return orders_b.confirm_order(order.id)

    with factory_a.write() as uow:  # the first side now holds the write lock
        entity = uow.orders.get_by_id(order.id)
        assert entity is not None
        if first == "confirm":
            entity.confirm()
        else:
            entity.update_item_quantity(product.id, 5)
        uow.orders.update(entity)
        with ThreadPoolExecutor(max_workers=1) as pool:
            second = pool.submit(second_operation)
            time.sleep(0.3)
            assert not second.done(), "the second side must wait for the lock"
            uow.commit()
            if first == "confirm":
                # The item change was refused: the order was confirmed first.
                with pytest.raises(OrderAlreadyConfirmedError):
                    second.result(timeout=10)
            else:
                # The confirmation saw the new quantity, because it ran second.
                second.result(timeout=10)

    final = orders_a.get_order(order.id)
    assert final.status is OrderStatus.CONFIRMED
    if first == "confirm":
        assert [i.quantity for i in final.items] == [1]
        assert final.total_amount == Decimal("2.50")
    else:
        assert [i.quantity for i in final.items] == [5]
        assert final.total_amount == Decimal("12.50")
    assert final.total_amount == sum((i.subtotal for i in final.items), Decimal(0))
