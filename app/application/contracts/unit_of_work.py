from types import TracebackType
from typing import Protocol, Self

from app.application.contracts.customer_repository import CustomerRepository
from app.application.contracts.order_repository import OrderRepository
from app.application.contracts.product_repository import ProductRepository


class UnitOfWork(Protocol):
    """One transaction, one session, shared by the three repositories.

    The repositories are available inside the ``with`` block. Leaving the block
    never commits: unfinished or failed work is rolled back (DEC-055).
    """

    # Read-only, so an implementation may expose its more specific repository types.
    @property
    def customers(self) -> CustomerRepository: ...

    @property
    def products(self) -> ProductRepository: ...

    @property
    def orders(self) -> OrderRepository: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class UnitOfWorkFactory(Protocol):
    """Creates a new unit of work for each business operation."""

    def read(self) -> UnitOfWork:
        """A read transaction for consistent reads."""
        ...

    def write(self) -> UnitOfWork:
        """A write transaction that holds the write lock before any state is read."""
        ...
