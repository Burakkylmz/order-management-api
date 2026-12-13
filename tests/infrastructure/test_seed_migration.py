"""Migration ``0002`` (``seed_executions``) on databases that hold data.

``test_migration.py`` covers the upgrade of an empty database (MIG-001) and the
comparison of tables, columns, indexes and foreign keys with the ORM models.
Every database here is temporary.

A downgrade to ``0001`` drops the seed marker. That is deliberate: the marker
lives only in the table of this migration. The business tables are not touched,
so the next seeding run sees their records, and seeds again if there are none.
"""

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.exc import IntegrityError

from app.application.seeding.contracts import SeedStatus
from app.application.seeding.database_seeder import DatabaseSeeder, SeedOutcome
from app.infrastructure.persistence.database import create_session_factory
from app.infrastructure.persistence.models import Base
from app.infrastructure.persistence.sqlalchemy_seed_unit_of_work import (
    SqlAlchemySeedUnitOfWorkFactory,
)
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader
from tests.conftest import PROJECT_ROOT

BUSINESS_TABLES = ("customers", "products", "orders", "order_items")

# Every column has a value that differs from its default, ids have gaps.
BUSINESS_DATA = """
INSERT INTO customers VALUES
 (3, 'Ada', 'Lovelace', 'Ada@Example.com', '2025-01-02 03:04:05.000006',
  '2025-02-03 04:05:06.000007'),
 (9, 'Grace', 'Hopper', 'grace@example.com', '2025-03-04 05:06:07.000008',
  '2025-04-05 06:07:08.000009');
INSERT INTO products VALUES
 (4, 'Pen', 'Blue ink', 250, 0, '2025-01-01 00:00:00.000001',
  '2025-01-01 00:00:00.000002'),
 (8, 'Pad', NULL, 99999999, 1, '2025-01-01 00:00:00.000003',
  '2025-01-01 00:00:00.000004');
INSERT INTO orders VALUES
 (5, 9, 'CONFIRMED', 750, '2025-05-05 05:05:05.000005',
  '2025-05-06 05:05:05.000005'),
 (7, 3, 'DRAFT', 0, '2025-06-06 06:06:06.000006',
  '2025-06-07 06:06:06.000006');
INSERT INTO order_items VALUES (11, 5, 4, 3, 250, 750);
"""


@pytest.fixture
def database(database_url: str) -> Path:
    return Path(database_url.removeprefix("sqlite:///"))


@pytest.fixture
def with_data_at_0001(alembic_config: Config, database: Path) -> Path:
    command.upgrade(alembic_config, "0001")
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executescript(BUSINESS_DATA)
    return database


def _query(database: Path, sql: str) -> list[tuple[Any, ...]]:
    with closing(sqlite3.connect(database)) as connection:
        return connection.execute(sql).fetchall()


def _execute(database: Path, sql: str) -> None:
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute(sql)


def _records(database: Path) -> dict[str, list[tuple[Any, ...]]]:
    """All columns of all business rows, and the id counters."""
    records = {
        table: _query(database, f"SELECT * FROM {table} ORDER BY id")
        for table in BUSINESS_TABLES
    }
    records["sqlite_sequence"] = _query(
        database, "SELECT * FROM sqlite_sequence ORDER BY name"
    )
    return records


def _schema(database: Path) -> list[tuple[Any, ...]]:
    """The definitions of the business tables and their indexes."""
    names = ", ".join(f"'{table}'" for table in BUSINESS_TABLES)
    return _query(
        database,
        f"SELECT type, name, sql FROM sqlite_master WHERE tbl_name IN ({names}) "
        "ORDER BY type, name",
    )


def _version(database: Path) -> str:
    return _query(database, "SELECT version_num FROM alembic_version")[0][0]


def _has_marker_table(database: Path) -> bool:
    return bool(
        _query(database, "SELECT 1 FROM sqlite_master WHERE name = 'seed_executions'")
    )


def _seed(url_engine: Engine) -> SeedOutcome:
    factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(url_engine))
    source = JsonSeedDatasetLoader(PROJECT_ROOT / "config" / "seed")
    return DatabaseSeeder(factory, source).run()


def test_upgrade_from_0001_adds_an_empty_marker_table_and_changes_nothing(
    alembic_config: Config, with_data_at_0001: Path
) -> None:
    """MIG-002 to MIG-005."""
    database = with_data_at_0001
    assert not _has_marker_table(database)
    records, schema = _records(database), _schema(database)
    assert all(records[table] for table in BUSINESS_TABLES)

    command.upgrade(alembic_config, "head")

    assert _version(database) == "0002"
    assert _query(database, "SELECT * FROM seed_executions") == []
    assert _records(database) == records
    assert _schema(database) == schema


def test_downgrade_drops_only_the_marker_and_upgrade_brings_it_back_empty(
    alembic_config: Config, with_data_at_0001: Path, database_url: str
) -> None:
    """MIG-006 to MIG-008."""
    database = with_data_at_0001
    command.upgrade(alembic_config, "head")
    _execute(
        database,
        "INSERT INTO seed_executions (id, status, dataset_version) "
        "VALUES (1, 'COMPLETED', '1')",
    )
    records, schema = _records(database), _schema(database)

    command.downgrade(alembic_config, "0001")

    assert _version(database) == "0001"
    assert not _has_marker_table(database)
    assert _records(database) == records
    assert _schema(database) == schema

    command.upgrade(alembic_config, "head")

    assert _query(database, "SELECT * FROM seed_executions") == []
    assert _records(database) == records
    assert _schema(database) == schema


def test_after_a_downgrade_existing_records_are_still_protected(
    alembic_config: Config, migrated_engine: Engine, database: Path
) -> None:
    """MIG-008: the lost marker is replaced by the existing data rule."""
    assert _seed(migrated_engine) is SeedOutcome.COMPLETED
    records = _records(database)

    command.downgrade(alembic_config, "0001")
    command.upgrade(alembic_config, "head")

    assert _seed(migrated_engine) is SeedOutcome.SKIPPED_EXISTING_DATA
    assert _records(database) == records


def test_after_a_downgrade_an_emptied_database_is_seeded_again(
    alembic_config: Config, migrated_engine: Engine, database: Path
) -> None:
    """The documented cost of losing the marker."""
    assert _seed(migrated_engine) is SeedOutcome.COMPLETED
    for table in reversed(BUSINESS_TABLES):
        _execute(database, f"DELETE FROM {table}")
    assert _seed(migrated_engine) is SeedOutcome.ALREADY_RECORDED

    command.downgrade(alembic_config, "0001")
    command.upgrade(alembic_config, "head")

    assert _seed(migrated_engine) is SeedOutcome.COMPLETED


def _check_constraints(engine: Engine) -> dict[str, list[tuple[str, str]]]:
    inspector = inspect(engine)
    return {
        table: sorted(
            (str(c["name"]), " ".join(c["sqltext"].split()))
            for c in inspector.get_check_constraints(table)
        )
        for table in inspector.get_table_names()
        if table != "alembic_version"
    }


def test_migrated_check_constraints_match_the_orm_models(
    migrated_engine: Engine, tmp_path: Path
) -> None:
    """MIG-009: Alembic's comparison does not look at CHECK constraints."""
    from_models = create_engine(f"sqlite:///{(tmp_path / 'models.db').as_posix()}")
    try:
        Base.metadata.create_all(from_models)
        expected = _check_constraints(from_models)
    finally:
        from_models.dispose()

    assert _check_constraints(migrated_engine) == expected
    assert [name for name, _ in expected["seed_executions"]] == [
        "ck_seed_executions_singleton",
        "ck_seed_executions_status_valid",
        "ck_seed_executions_version_matches_status",
    ]


def test_a_second_marker_cannot_be_added(migrated_engine: Engine) -> None:
    """MIG-010. A marker with another id is covered by the seeder tests."""
    factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(migrated_engine))
    with factory.write() as uow:
        uow.seed_executions.add(SeedStatus.COMPLETED, "1")
        uow.commit()

    with pytest.raises(IntegrityError, match="UNIQUE constraint failed"):
        with factory.write() as uow:
            uow.seed_executions.add(SeedStatus.SKIPPED_EXISTING_DATA, None)


@pytest.mark.parametrize(
    ("status", "error"),
    [("NULL", "NOT NULL"), ("'completed'", "CHECK"), ("''", "CHECK")],
)
def test_the_status_must_be_one_of_the_known_values(
    migrated_engine: Engine, database: Path, status: str, error: str
) -> None:
    """MIG-011."""
    with pytest.raises(sqlite3.IntegrityError, match=f"{error} constraint failed"):
        _execute(
            database,
            f"INSERT INTO seed_executions (id, status) VALUES (1, {status})",
        )
