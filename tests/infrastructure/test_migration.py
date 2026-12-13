import warnings

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect, text

from app.infrastructure.persistence.models import Base

EXPECTED_TABLES = {
    "customers",
    "products",
    "orders",
    "order_items",
    "seed_executions",
}


def _table_names(url: str) -> set[str]:
    engine = create_engine(url)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_upgrade_creates_the_expected_tables(
    alembic_config: Config, database_url: str
) -> None:
    command.upgrade(alembic_config, "head")

    assert _table_names(database_url) == EXPECTED_TABLES | {"alembic_version"}


def test_downgrade_removes_the_tables(
    alembic_config: Config, database_url: str
) -> None:
    command.upgrade(alembic_config, "head")

    command.downgrade(alembic_config, "base")

    assert _table_names(database_url) == {"alembic_version"}


def test_upgrade_is_repeatable(alembic_config: Config, database_url: str) -> None:
    command.upgrade(alembic_config, "head")

    command.upgrade(alembic_config, "head")

    assert EXPECTED_TABLES <= _table_names(database_url)


def test_email_uniqueness_index_is_created(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        sql = connection.execute(
            text(
                "SELECT sql FROM sqlite_master "
                "WHERE name = 'uq_customers_email_normalized'"
            )
        ).scalar_one()

    assert "UNIQUE" in sql.upper()
    assert "lower(email)" in sql


def test_migrated_schema_matches_the_orm_models(migrated_engine: Engine) -> None:
    with migrated_engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        with warnings.catch_warnings():
            # SQLite cannot reflect the expression index, so Alembic skips it.
            # It is checked separately above.
            warnings.filterwarnings("ignore", message=".*expression-based index.*")
            differences = compare_metadata(context, Base.metadata)

    assert differences == []
