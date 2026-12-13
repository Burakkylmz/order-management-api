"""The seeder with the shipped dataset on a temporary database.

Failures are induced in the database itself (triggers and a real lock), so the
rollback is verified against SQLite and not against a test double.
"""

import sqlite3
from collections.abc import Iterator
from dataclasses import replace
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import Engine, create_engine, event, make_url, text
from sqlalchemy.exc import IntegrityError

from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    DatabaseBusyError,
)
from app.application.seeding.contracts import SeedStatus
from app.application.seeding.database_seeder import (
    DatabaseSeeder,
    SeedOutcome,
    SeedRecordError,
)
from app.application.seeding.dataset import SeedDataset, SeedOrderItem
from app.application.services.customer_service import CustomerService
from app.application.services.product_service import ProductService
from app.domain.enums import OrderStatus
from app.domain.exceptions import (
    DomainValidationError,
    DuplicateOrderItemError,
    OrderHasNoItemsError,
)
from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.sqlalchemy_seed_unit_of_work import (
    SqlAlchemySeedUnitOfWorkFactory,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader
from tests.conftest import PROJECT_ROOT, FakeClock

TABLES = ("customers", "products", "orders", "order_items", "seed_executions")
EMPTY = (0, 0, 0, 0, 0)
SEEDED = (20, 30, 50, 150, 1)


class ShippedDataset:
    def load(self) -> SeedDataset:
        return JsonSeedDatasetLoader(PROJECT_ROOT / "config" / "seed").load()


class Fixed:
    def __init__(self, dataset: SeedDataset) -> None:
        self.dataset = dataset

    def load(self) -> SeedDataset:
        return self.dataset


class Unreadable:
    """For runs that must not read the dataset at all."""

    def load(self) -> SeedDataset:
        raise AssertionError("the dataset must not be read")


def _query(url: str, sql: str) -> list[tuple[Any, ...]]:
    """Read through an independent engine, outside the seeder's session."""
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            return [tuple(row) for row in connection.execute(text(sql))]
    finally:
        engine.dispose()


def _execute(engine: Engine, *statements: str) -> None:
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def _counts(url: str) -> tuple[int, ...]:
    return tuple(_query(url, f"SELECT COUNT(*) FROM {table}")[0][0] for table in TABLES)


def _snapshot(url: str) -> list[list[tuple[Any, ...]]]:
    return [_query(url, f"SELECT * FROM {table} ORDER BY id") for table in TABLES]


@pytest.fixture
def seed_uow_factory(
    migrated_engine: Engine, clock: FakeClock
) -> SqlAlchemySeedUnitOfWorkFactory:
    return SqlAlchemySeedUnitOfWorkFactory(
        create_session_factory(migrated_engine), clock
    )


def test_an_empty_database_is_seeded_with_its_marker(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory, clock: FakeClock
) -> None:
    outcome = DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()

    assert outcome is SeedOutcome.COMPLETED
    with seed_uow_factory.write() as uow:
        marker = uow.seed_executions.get()
    assert marker is not None
    assert (marker.status, marker.dataset_version) == (SeedStatus.COMPLETED, "1")
    assert marker.executed_at == clock.now


def test_a_second_run_changes_nothing(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory, database_url: str
) -> None:
    DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()
    assert _counts(database_url) == SEEDED
    before = _snapshot(database_url)

    outcome = DatabaseSeeder(seed_uow_factory, Unreadable()).run()

    assert outcome is SeedOutcome.ALREADY_RECORDED
    assert _snapshot(database_url) == before


def test_the_marker_is_read_by_a_new_engine(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory, database_url: str
) -> None:
    DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()
    engine = create_db_engine(DatabaseSettings(url=database_url))
    try:
        factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(engine))

        outcome = DatabaseSeeder(factory, Unreadable()).run()
    finally:
        engine.dispose()

    assert outcome is SeedOutcome.ALREADY_RECORDED


@pytest.mark.parametrize("existing", ["customer", "product"])
def test_existing_business_data_is_left_alone_and_recorded(
    existing: str,
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    uow_factory: SqlAlchemyUnitOfWorkFactory,
    database_url: str,
) -> None:
    if existing == "customer":
        CustomerService(uow_factory).create_customer("A", "B", "a@example.com")
    else:
        ProductService(uow_factory).create_product("Pen", Decimal("2.50"))
    before = _snapshot(database_url)[:4]

    outcome = DatabaseSeeder(seed_uow_factory, Unreadable()).run()

    assert outcome is SeedOutcome.SKIPPED_EXISTING_DATA
    assert _snapshot(database_url)[:4] == before
    marker = _query(database_url, "SELECT status, dataset_version FROM seed_executions")
    assert marker == [("SKIPPED_EXISTING_DATA", None)]
    again = DatabaseSeeder(seed_uow_factory, Unreadable()).run()
    assert again is SeedOutcome.ALREADY_RECORDED


def test_deleted_data_and_a_new_dataset_version_do_not_reseed(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    migrated_engine: Engine,
    database_url: str,
) -> None:
    DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()
    _execute(
        migrated_engine,
        "DELETE FROM order_items",
        "DELETE FROM orders",
        "DELETE FROM products",
        "DELETE FROM customers",
    )
    newer = replace(ShippedDataset().load(), version="2")

    outcome = DatabaseSeeder(seed_uow_factory, Fixed(newer)).run()

    assert outcome is SeedOutcome.ALREADY_RECORDED
    assert _counts(database_url) == (0, 0, 0, 0, 1)


# The condition makes each step fail as late as possible, after most of the work.
FAILURE_POINTS = {
    "customer": "INSERT ON customers WHEN (SELECT COUNT(*) FROM customers) = 19",
    "product": "INSERT ON products WHEN (SELECT COUNT(*) FROM products) = 29",
    "order": "INSERT ON orders WHEN (SELECT COUNT(*) FROM orders) = 49",
    "order_item": "INSERT ON order_items WHEN (SELECT COUNT(*) FROM order_items) = 149",
    "confirmation": "UPDATE ON orders WHEN NEW.status = 'CONFIRMED'",
    "price_update": "UPDATE ON products WHEN NEW.price_minor <> OLD.price_minor",
    "deactivation": "UPDATE ON products WHEN NEW.is_active = 0",
}


@pytest.mark.parametrize("point", FAILURE_POINTS)
def test_a_database_failure_leaves_neither_records_nor_marker(
    point: str,
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    migrated_engine: Engine,
    database_url: str,
) -> None:
    _execute(
        migrated_engine,
        f"CREATE TRIGGER induced BEFORE {FAILURE_POINTS[point]} "
        "BEGIN SELECT RAISE(ABORT, 'induced failure'); END",
    )

    with pytest.raises(SeedRecordError) as error:
        DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()

    assert "induced failure" in str(error.value.__cause__)
    assert _counts(database_url) == EMPTY

    # A failed run is not recorded, so the next one succeeds.
    _execute(migrated_engine, "DROP TRIGGER induced")
    assert DatabaseSeeder(seed_uow_factory, ShippedDataset()).run() == "COMPLETED"
    assert _counts(database_url) == SEEDED


def test_a_failed_marker_insert_rolls_back_the_records(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    migrated_engine: Engine,
    database_url: str,
) -> None:
    _execute(
        migrated_engine,
        "CREATE TRIGGER induced BEFORE INSERT ON seed_executions "
        "BEGIN SELECT RAISE(ABORT, 'induced failure'); END",
    )

    with pytest.raises(IntegrityError, match="induced failure"):
        DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()

    assert _counts(database_url) == EMPTY


@pytest.fixture
def quick_engine(database_url: str, migrated_engine: Engine) -> Iterator[Engine]:
    """Connections that give up on a lock after 100 ms."""
    engine = create_db_engine(DatabaseSettings(url=database_url, busy_timeout_ms=100))
    yield engine
    engine.dispose()


def test_a_failed_physical_commit_leaves_nothing(
    quick_engine: Engine, database_url: str
) -> None:
    statements: list[str] = []

    @event.listens_for(quick_engine, "before_cursor_execute")
    def _record(*args: Any) -> None:
        statements.append(args[2])

    factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(quick_engine))
    reader = sqlite3.connect(str(make_url(database_url).database), isolation_level=None)
    try:
        # An open read transaction lets the seeder write but not COMMIT.
        reader.execute("BEGIN")
        reader.execute("SELECT COUNT(*) FROM customers").fetchone()

        with pytest.raises(DatabaseBusyError):
            DatabaseSeeder(factory, ShippedDataset()).run()
    finally:
        reader.close()

    # Every write, the marker included, was accepted. Only the COMMIT failed.
    assert any(s.startswith("INSERT INTO seed_executions") for s in statements)
    assert _counts(database_url) == EMPTY
    assert DatabaseSeeder(factory, ShippedDataset()).run() == "COMPLETED"


def _with_duplicate_email(dataset: SeedDataset) -> SeedDataset:
    *others, last = dataset.customers
    duplicate = replace(last, email=others[0].email.upper())
    return replace(dataset, customers=(*others, duplicate))


def _with_zero_price(dataset: SeedDataset) -> SeedDataset:
    """Rejected by the entity before the service opens its unit of work."""
    *others, last = dataset.products
    free = replace(last, price=Decimal("0.00"))
    return replace(dataset, products=(*others, free))


def _with_last_item_order(dataset: SeedDataset, **changes: Any) -> SeedDataset:
    """Change the last order that has items."""
    orders = list(dataset.orders)
    position = max(i for i, order in enumerate(orders) if order.items)
    orders[position] = replace(orders[position], **changes)
    return replace(dataset, orders=tuple(orders))


def _last_items(dataset: SeedDataset) -> tuple[SeedOrderItem, ...]:
    return [order.items for order in dataset.orders if order.items][-1]


def _with_zero_quantity(dataset: SeedDataset) -> SeedDataset:
    first, *others = _last_items(dataset)
    return _with_last_item_order(dataset, items=(replace(first, quantity=0), *others))


def _with_a_repeated_product(dataset: SeedDataset) -> SeedDataset:
    items = _last_items(dataset)
    return _with_last_item_order(dataset, items=(*items, items[0]))


def _with_a_confirmed_empty_order(dataset: SeedDataset) -> SeedDataset:
    return _with_last_item_order(dataset, items=(), status=OrderStatus.CONFIRMED)


@pytest.mark.parametrize(
    ("corrupt", "cause"),
    [
        (_with_duplicate_email, CustomerEmailAlreadyExistsError),
        (_with_zero_price, DomainValidationError),
        (_with_zero_quantity, DomainValidationError),
        (_with_a_repeated_product, DuplicateOrderItemError),
        (_with_a_confirmed_empty_order, OrderHasNoItemsError),
    ],
)
def test_a_rejected_business_rule_rolls_everything_back(
    corrupt: Any,
    cause: type[Exception],
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    database_url: str,
) -> None:
    source = Fixed(corrupt(ShippedDataset().load()))

    with pytest.raises(SeedRecordError) as error:
        DatabaseSeeder(seed_uow_factory, source).run()

    assert isinstance(error.value.__cause__, cause)
    assert _counts(database_url) == EMPTY


@pytest.mark.parametrize(
    "values",
    [
        "(2, 'COMPLETED', '1')",
        "(1, 'FAILED', NULL)",
        "(1, 'COMPLETED', NULL)",
        "(1, 'SKIPPED_EXISTING_DATA', '1')",
    ],
)
def test_the_database_rejects_an_invalid_marker(
    values: str, migrated_engine: Engine
) -> None:
    with pytest.raises(IntegrityError, match="CHECK constraint failed"):
        _execute(
            migrated_engine,
            "INSERT INTO seed_executions (id, status, dataset_version) "
            f"VALUES {values}",
        )


def test_a_whole_run_is_one_transaction_with_one_commit(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory, migrated_engine: Engine
) -> None:
    begins: list[str] = []
    ends: list[str] = []

    @event.listens_for(migrated_engine, "before_cursor_execute")
    def _record(*args: Any) -> None:
        if args[2].startswith(("BEGIN", "SAVEPOINT")):
            begins.append(args[2])

    event.listen(migrated_engine, "commit", lambda _: ends.append("commit"))
    event.listen(migrated_engine, "rollback", lambda _: ends.append("rollback"))

    DatabaseSeeder(seed_uow_factory, ShippedDataset()).run()

    assert begins == ["BEGIN IMMEDIATE"]
    assert ends == ["commit"]


def test_deleted_data_after_a_skip_does_not_seed(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    uow_factory: SqlAlchemyUnitOfWorkFactory,
    migrated_engine: Engine,
    database_url: str,
) -> None:
    CustomerService(uow_factory).create_customer("A", "B", "a@example.com")
    first = DatabaseSeeder(seed_uow_factory, Unreadable()).run()
    assert first is SeedOutcome.SKIPPED_EXISTING_DATA
    _execute(migrated_engine, "DELETE FROM customers")

    outcome = DatabaseSeeder(seed_uow_factory, Unreadable()).run()

    assert outcome is SeedOutcome.ALREADY_RECORDED
    assert _counts(database_url) == (0, 0, 0, 0, 1)


def test_a_failed_skip_marker_is_not_recorded(
    seed_uow_factory: SqlAlchemySeedUnitOfWorkFactory,
    uow_factory: SqlAlchemyUnitOfWorkFactory,
    migrated_engine: Engine,
    database_url: str,
) -> None:
    CustomerService(uow_factory).create_customer("A", "B", "a@example.com")
    before = _snapshot(database_url)
    _execute(
        migrated_engine,
        "CREATE TRIGGER induced BEFORE INSERT ON seed_executions "
        "BEGIN SELECT RAISE(ABORT, 'induced failure'); END",
    )

    with pytest.raises(IntegrityError, match="induced failure"):
        DatabaseSeeder(seed_uow_factory, Unreadable()).run()

    assert _snapshot(database_url) == before
    _execute(migrated_engine, "DROP TRIGGER induced")
    again = DatabaseSeeder(seed_uow_factory, Unreadable()).run()
    assert again is SeedOutcome.SKIPPED_EXISTING_DATA
