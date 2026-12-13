"""Two seeders on independent connections to the same database.

The first one is held inside its write transaction while the second one starts,
so the order of events is certain.
"""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from sqlalchemy import Engine, event, text

from app.application.exceptions import DatabaseBusyError
from app.application.seeding.database_seeder import DatabaseSeeder, SeedOutcome
from app.application.seeding.dataset import SeedDataset
from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.sqlalchemy_seed_unit_of_work import (
    SqlAlchemySeedUnitOfWorkFactory,
)
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader
from tests.conftest import PROJECT_ROOT


class Held:
    """Signals that the write lock is held, then waits to be released."""

    def __init__(self) -> None:
        self.loading = Event()
        self.release = Event()

    def load(self) -> SeedDataset:
        self.loading.set()
        assert self.release.wait(timeout=10)
        return JsonSeedDatasetLoader(PROJECT_ROOT / "config" / "seed").load()


class Unreadable:
    def load(self) -> SeedDataset:
        raise AssertionError("the second run must not read the dataset")


def _seeder(engine: Engine, source: Held | Unreadable) -> DatabaseSeeder:
    factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(engine))
    return DatabaseSeeder(factory, source)


@pytest.fixture
def second_engine(migrated_engine: Engine, database_url: str) -> Iterator[Engine]:
    engine = create_db_engine(DatabaseSettings(url=database_url))
    yield engine
    engine.dispose()


def _customer_count(engine: Engine) -> int:
    with engine.connect() as connection:
        return int(
            connection.execute(text("SELECT COUNT(*) FROM customers")).scalar_one()
        )


def test_a_concurrent_run_waits_and_then_skips(
    migrated_engine: Engine, second_engine: Engine
) -> None:
    held = Held()
    asking_for_the_lock = Event()

    @event.listens_for(second_engine, "before_cursor_execute")
    def _watch(*args: object) -> None:
        if args[2] == "BEGIN IMMEDIATE":
            asking_for_the_lock.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_seeder(migrated_engine, held).run)
        try:
            assert held.loading.wait(timeout=10)
            second = pool.submit(_seeder(second_engine, Unreadable()).run)
            assert asking_for_the_lock.wait(timeout=10)
            # Bounded observation only: the outcome does not depend on it.
            time.sleep(0.3)
            assert not second.done(), "the second run must wait for the lock"
        finally:
            held.release.set()

        assert first.result(timeout=30) is SeedOutcome.COMPLETED
        assert second.result(timeout=30) is SeedOutcome.ALREADY_RECORDED

    assert _customer_count(migrated_engine) == 20


def test_a_run_that_cannot_get_the_lock_fails_without_writing(
    migrated_engine: Engine, database_url: str
) -> None:
    held = Held()
    impatient = create_db_engine(DatabaseSettings(url=database_url, busy_timeout_ms=50))
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(_seeder(migrated_engine, held).run)
            try:
                assert held.loading.wait(timeout=10)
                with pytest.raises(DatabaseBusyError):
                    _seeder(impatient, Unreadable()).run()
            finally:
                held.release.set()

            assert first.result(timeout=30) is SeedOutcome.COMPLETED
    finally:
        impatient.dispose()

    assert _customer_count(migrated_engine) == 20
