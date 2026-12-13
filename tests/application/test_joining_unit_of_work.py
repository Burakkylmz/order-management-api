"""The joined units of work used by database seeding only."""

from typing import Any

import pytest
from sqlalchemy import Engine, event

from app.application.exceptions import CustomerEmailAlreadyExistsError
from app.application.seeding.joining_unit_of_work import (
    JoiningUnitOfWorkFactory,
    SeedTransactionAbortedError,
)
from app.application.services.customer_service import CustomerService
from app.domain.entities import Customer
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)

Factory = SqlAlchemyUnitOfWorkFactory


def _customer(email: str = "ada@example.com") -> Customer:
    return Customer("Ada", "Lovelace", email)


def _count(factory: Factory) -> int:
    with factory.read() as uow:
        return len(uow.customers.list())


def test_a_joined_commit_is_not_a_physical_commit(uow_factory: Factory) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            CustomerService(joined).create_customer("Ada", "L", "ada@example.com")
        # no outer commit

    assert _count(uow_factory) == 0


def test_the_outer_commit_makes_the_joined_work_durable(uow_factory: Factory) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            service = CustomerService(joined)
            service.create_customer("Ada", "L", "ada@example.com")
            service.create_customer("Grace", "H", "grace@example.com")
        outer.commit()

    assert _count(uow_factory) == 2


def test_joined_units_start_no_transaction_of_their_own(
    uow_factory: Factory, migrated_engine: Engine
) -> None:
    statements: list[str] = []

    @event.listens_for(migrated_engine, "before_cursor_execute")
    def _record(*args: Any) -> None:
        statements.append(args[2])

    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            service = CustomerService(joined)
            service.create_customer("Ada", "L", "ada@example.com")
            service.list_customers()

    assert [s for s in statements if s.startswith("BEGIN")] == ["BEGIN IMMEDIATE"]


def test_leaving_a_joined_unit_keeps_the_outer_session_open(
    uow_factory: Factory,
) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            with joined.write() as uow:
                uow.customers.add(_customer())
                uow.commit()

            assert len(outer.customers.list()) == 1


def test_a_read_unit_needs_no_commit(uow_factory: Factory) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            with joined.read() as uow:
                uow.customers.list()


def _fail_inside(joined: JoiningUnitOfWorkFactory) -> None:
    with joined.write() as uow:
        uow.customers.add(_customer("b@example.com"))
        raise RuntimeError("boom")


def _roll_back(joined: JoiningUnitOfWorkFactory) -> None:
    with joined.write() as uow:
        uow.customers.add(_customer("b@example.com"))
        uow.rollback()


def _roll_back_then_commit(joined: JoiningUnitOfWorkFactory) -> None:
    with joined.write() as uow:
        uow.rollback()
        uow.commit()


def _forget_to_commit(joined: JoiningUnitOfWorkFactory) -> None:
    with joined.write() as uow:
        uow.customers.add(_customer("b@example.com"))


def _use_after_commit(joined: JoiningUnitOfWorkFactory) -> None:
    with joined.write() as uow:
        uow.commit()
        uow.customers.add(_customer("b@example.com"))


def _fail_in_a_service(joined: JoiningUnitOfWorkFactory) -> None:
    CustomerService(joined).create_customer("Ada", "L", "a@example.com")


@pytest.mark.parametrize(
    "failing_operation",
    [
        _fail_inside,
        _roll_back,
        _roll_back_then_commit,
        _forget_to_commit,
        _use_after_commit,
        _fail_in_a_service,
    ],
)
def test_a_swallowed_failure_still_prevents_the_outer_commit(
    failing_operation: Any, uow_factory: Factory
) -> None:
    with pytest.raises(SeedTransactionAbortedError):
        with uow_factory.write() as outer:
            with JoiningUnitOfWorkFactory(outer) as joined:
                CustomerService(joined).create_customer("Ada", "L", "a@example.com")
                try:
                    failing_operation(joined)
                except RuntimeError, CustomerEmailAlreadyExistsError:
                    pass
            outer.commit()  # never reached

    assert _count(uow_factory) == 0


def test_no_further_unit_is_handed_out_after_a_failure(uow_factory: Factory) -> None:
    with pytest.raises(SeedTransactionAbortedError):
        with uow_factory.write() as outer:
            with JoiningUnitOfWorkFactory(outer) as joined:
                with joined.write() as uow:
                    uow.rollback()
                joined.read()


def test_a_propagating_error_is_not_replaced(uow_factory: Factory) -> None:
    with pytest.raises(RuntimeError, match="boom"):
        with uow_factory.write() as outer:
            with JoiningUnitOfWorkFactory(outer) as joined:
                _fail_inside(joined)
            outer.commit()

    assert _count(uow_factory) == 0


def test_the_factory_works_only_inside_its_block_and_only_once(
    uow_factory: Factory,
) -> None:
    with uow_factory.write() as outer:
        factory = JoiningUnitOfWorkFactory(outer)
        with pytest.raises(RuntimeError):
            factory.write()

        with factory:
            kept = factory.write()

        with pytest.raises(RuntimeError):
            factory.read()
        with pytest.raises(RuntimeError):
            kept.__enter__()
        with pytest.raises(RuntimeError):
            factory.__enter__()


def test_a_finished_unit_cannot_be_used(uow_factory: Factory) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            with joined.write() as uow:
                uow.commit()

            with pytest.raises(RuntimeError):
                uow.commit()
            with pytest.raises(RuntimeError):
                uow.rollback()
            with pytest.raises(RuntimeError):
                _ = uow.customers


def test_an_active_joined_unit_cannot_be_entered_again(uow_factory: Factory) -> None:
    with uow_factory.write() as outer:
        with JoiningUnitOfWorkFactory(outer) as joined:
            with joined.write() as uow:
                with pytest.raises(RuntimeError, match="already active"):
                    uow.__enter__()
                uow.commit()
