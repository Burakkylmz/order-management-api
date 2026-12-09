from types import TracebackType
from typing import NoReturn, Self

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.application.exceptions import DatabaseBusyError
from app.infrastructure.persistence.database import BEGIN_MODE_OPTION
from app.infrastructure.persistence.error_translation import is_database_locked
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock, utc_now
from app.infrastructure.persistence.repositories.sqlalchemy_customer_repository import (
    SqlAlchemyCustomerRepository,
)
from app.infrastructure.persistence.repositories.sqlalchemy_order_repository import (
    SqlAlchemyOrderRepository,
)
from app.infrastructure.persistence.repositories.sqlalchemy_product_repository import (
    SqlAlchemyProductRepository,
)


class SqlAlchemyUnitOfWork:
    """One Session and one transaction shared by the three repositories.

    A write unit of work starts ``BEGIN IMMEDIATE`` when it is entered, before
    any business state is read (DEC-061). A read unit of work starts a plain
    ``BEGIN``. Leaving the block never commits: whatever is not committed
    explicitly is rolled back, and the Session is always closed (DEC-055).
    """

    customers: SqlAlchemyCustomerRepository
    products: SqlAlchemyProductRepository
    orders: SqlAlchemyOrderRepository

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        write: bool,
        clock: Clock = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._write = write
        self._clock = clock
        self._session: Session | None = None

    def __enter__(self) -> Self:
        session = self._session_factory()
        mode = "IMMEDIATE" if self._write else "DEFERRED"
        try:
            session.connection(execution_options={BEGIN_MODE_OPTION: mode})
        except BaseException as exc:
            session.close()
            _raise_translated(exc)
        self._session = session
        self.customers = SqlAlchemyCustomerRepository(session, self._clock)
        self.products = SqlAlchemyProductRepository(session, self._clock)
        self.orders = SqlAlchemyOrderRepository(session, self._clock)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        session = self._open_session()
        self._session = None
        try:
            session.rollback()  # does nothing after a commit
        finally:
            session.close()
        if exc is not None:
            translated = _translated(exc)
            if translated is not exc:
                raise translated from exc

    def commit(self) -> None:
        try:
            self._open_session().commit()
        except BaseException as exc:
            _raise_translated(exc)

    def rollback(self) -> None:
        self._open_session().rollback()

    def _open_session(self) -> Session:
        if self._session is None:
            raise RuntimeError("The unit of work is not active.")
        return self._session


class SqlAlchemyUnitOfWorkFactory:
    """Creates a unit of work for each business operation."""

    def __init__(
        self, session_factory: sessionmaker[Session], clock: Clock = utc_now
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def read(self) -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(
            self._session_factory, write=False, clock=self._clock
        )

    def write(self) -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(
            self._session_factory, write=True, clock=self._clock
        )


def _translated(exc: BaseException) -> BaseException:
    """Return the application exception for a recognized lock failure, else ``exc``."""
    if isinstance(exc, OperationalError) and is_database_locked(exc):
        return DatabaseBusyError()
    return exc


def _raise_translated(exc: BaseException) -> NoReturn:
    translated = _translated(exc)
    if translated is exc:
        raise exc
    raise translated from exc
