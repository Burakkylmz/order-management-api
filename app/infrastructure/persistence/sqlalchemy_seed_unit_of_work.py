"""The Unit of Work of database seeding: the normal one plus the seed marker."""

from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.mappers.timestamp_mapper import Clock, utc_now
from app.infrastructure.persistence.repositories.sqlalchemy_seed_execution_repository import (  # noqa: E501
    SqlAlchemySeedExecutionRepository,
)
from app.infrastructure.persistence.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork


class SqlAlchemySeedUnitOfWork(SqlAlchemyUnitOfWork):
    """Transaction behaviour is inherited unchanged."""

    seed_executions: SqlAlchemySeedExecutionRepository

    def __enter__(self) -> Self:
        super().__enter__()
        self.seed_executions = SqlAlchemySeedExecutionRepository(
            self._open_session(), self._clock
        )
        return self


class SqlAlchemySeedUnitOfWorkFactory:
    def __init__(
        self, session_factory: sessionmaker[Session], clock: Clock = utc_now
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def write(self) -> SqlAlchemySeedUnitOfWork:
        return SqlAlchemySeedUnitOfWork(
            self._session_factory, write=True, clock=self._clock
        )
