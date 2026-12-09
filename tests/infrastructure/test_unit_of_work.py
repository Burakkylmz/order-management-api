from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import Engine, event

from app.application.exceptions import DatabaseBusyError
from app.domain.entities import Customer, Order, Product
from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)

Factory = SqlAlchemyUnitOfWorkFactory


def _customer(email: str = "ada@example.com") -> Customer:
    return Customer("Ada", "Lovelace", email)


def _customer_count(factory: Factory) -> int:
    with factory.read() as uow:
        return len(uow.customers.list())


def test_commit_makes_the_work_visible_to_later_units(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        uow.customers.add(_customer())
        uow.commit()

    assert _customer_count(uow_factory) == 1


def test_leaving_the_block_without_commit_rolls_back(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        uow.customers.add(_customer())

    assert _customer_count(uow_factory) == 0


def test_there_is_no_automatic_commit_on_a_clean_exit(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        uow.customers.add(_customer("a@example.com"))
        uow.commit()
        uow.customers.add(
            _customer("b@example.com")
        )  # after the commit, never committed

    assert _customer_count(uow_factory) == 1


def test_an_exception_rolls_back_and_is_not_swallowed(uow_factory: Factory) -> None:
    with pytest.raises(ValueError, match="boom"):
        with uow_factory.write() as uow:
            uow.customers.add(_customer())
            raise ValueError("boom")

    assert _customer_count(uow_factory) == 0


def test_explicit_rollback_discards_the_work(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        uow.customers.add(_customer())
        uow.rollback()
        uow.commit()

    assert _customer_count(uow_factory) == 0


def test_repositories_share_one_session_and_transaction(uow_factory: Factory) -> None:
    """The order references rows that are not committed yet, so the foreign keys
    only hold if every repository works on the same connection."""
    with uow_factory.write() as uow:
        customer = uow.customers.add(_customer())
        product = uow.products.add(Product("Pen", Decimal("2.50")))
        order = Order(customer.id or 0)
        order.add_item(product, 1)
        uow.orders.add(order)
        uow.commit()

    with uow_factory.read() as uow:
        assert len(uow.orders.list()) == 1


def test_a_failed_operation_rolls_back_every_repository(uow_factory: Factory) -> None:
    with pytest.raises(RuntimeError):
        with uow_factory.write() as uow:
            customer = uow.customers.add(_customer())
            uow.orders.add(Order(customer.id or 0))
            raise RuntimeError("fail after two writes")

    with uow_factory.read() as uow:
        assert uow.customers.list() == []
        assert uow.orders.list() == []


def test_the_unit_is_closed_after_the_block(uow_factory: Factory) -> None:
    with uow_factory.write() as uow:
        pass

    with pytest.raises(RuntimeError):
        uow.commit()


def test_the_connection_is_released_after_each_unit(
    uow_factory: Factory, migrated_engine: Engine
) -> None:
    for _ in range(3):
        with uow_factory.write() as uow:
            uow.customers.list()

    assert migrated_engine.pool.checkedout() == 0  # type: ignore[attr-defined]


def test_transactions_are_explicit_begin_statements(migrated_engine: Engine) -> None:
    """The engine emits BEGIN itself: IMMEDIATE for writes, plain BEGIN for reads."""
    statements: list[str] = []

    @event.listens_for(migrated_engine, "before_cursor_execute")
    def _record(*args: Any) -> None:
        statements.append(args[2])  # (conn, cursor, statement, ...)

    factory = SqlAlchemyUnitOfWorkFactory(create_session_factory(migrated_engine))
    with factory.write():
        pass
    with factory.read():
        pass

    begins = [s for s in statements if s.startswith("BEGIN")]
    assert begins == ["BEGIN IMMEDIATE", "BEGIN DEFERRED"]


@pytest.fixture
def quick_lock_factory(database_url: str, migrated_engine: Engine) -> Iterator[Factory]:
    """A factory whose connections give up on a lock after 50 ms."""
    engine = create_db_engine(DatabaseSettings(url=database_url, busy_timeout_ms=50))
    yield SqlAlchemyUnitOfWorkFactory(create_session_factory(engine))
    engine.dispose()


def test_a_write_unit_holds_the_write_lock_before_any_statement(
    quick_lock_factory: Factory,
) -> None:
    with quick_lock_factory.write():  # no statement has been executed yet
        with pytest.raises(DatabaseBusyError):
            with quick_lock_factory.write():
                pass


def test_readers_are_not_blocked_by_an_open_write_unit(
    quick_lock_factory: Factory,
) -> None:
    with quick_lock_factory.write():
        with quick_lock_factory.read() as reader:
            assert reader.customers.list() == []


def test_a_lock_failure_during_the_work_is_translated(
    quick_lock_factory: Factory,
) -> None:
    """A read unit that tries to write while another writer holds the lock."""
    with quick_lock_factory.write():
        with pytest.raises(DatabaseBusyError):
            with quick_lock_factory.read() as late_writer:
                late_writer.customers.add(_customer())


def test_a_lock_failure_at_commit_is_translated_and_rolled_back(
    quick_lock_factory: Factory,
) -> None:
    """A reader that is still active prevents the writer from committing."""
    with quick_lock_factory.read() as reader:
        reader.customers.list()  # the reader now holds a shared lock
        with pytest.raises(DatabaseBusyError):
            with quick_lock_factory.write() as writer:
                writer.customers.add(_customer())
                writer.commit()

    assert _customer_count(quick_lock_factory) == 0


def test_the_lock_is_released_when_the_writer_finishes(
    quick_lock_factory: Factory,
) -> None:
    with quick_lock_factory.write():
        pass

    with quick_lock_factory.write() as uow:
        uow.customers.add(_customer())
        uow.commit()
