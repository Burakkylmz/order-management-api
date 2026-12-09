from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine

from app.infrastructure.configuration.settings import DatabaseSettings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class FakeClock:
    """A deterministic clock. Time only moves when a test advances it."""

    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float = 60) -> datetime:
        self.now += timedelta(seconds=seconds)
        return self.now


@pytest.fixture(autouse=True)
def database_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """Point every test at its own temporary database, never the development one.

    The environment variable has the highest configuration priority, so even
    code that loads the settings by accident cannot reach ``data/``.
    """
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setenv("OMA_DATABASE__URL", url)
    return url


@pytest.fixture
def alembic_config(database_url: str) -> Config:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return config


@pytest.fixture
def migrated_engine(alembic_config: Config, database_url: str) -> Iterator[Engine]:
    """An engine for a temporary database upgraded to the latest migration."""
    command.upgrade(alembic_config, "head")
    engine = create_db_engine(DatabaseSettings(url=database_url))
    yield engine
    engine.dispose()


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def uow_factory(
    migrated_engine: Engine, clock: FakeClock
) -> SqlAlchemyUnitOfWorkFactory:
    """Unit of work factory on a temporary migrated database and a fake clock."""
    return SqlAlchemyUnitOfWorkFactory(create_session_factory(migrated_engine), clock)
