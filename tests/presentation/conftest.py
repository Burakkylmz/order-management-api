from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.infrastructure.configuration.settings import DatabaseSettings, Settings
from app.main import create_app
from tests.conftest import FakeClock
from tests.presentation.helpers import Api


@pytest.fixture
def client(
    migrated_engine: Engine, database_url: str, clock: FakeClock
) -> Iterator[TestClient]:
    """An application on its own migrated temporary database and a fake clock.

    ``raise_server_exceptions=False`` lets a test see the 500 response that a real
    client would receive.
    """
    settings = Settings(database=DatabaseSettings(url=database_url))
    app = create_app(settings, clock=clock)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def api(client: TestClient) -> Api:
    return Api(client)
