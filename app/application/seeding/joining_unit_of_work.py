"""Let existing application services take part in one outer transaction.

For database seeding only. Every service operation normally commits its own unit
of work, so calling services one after another cannot be atomic. The factory
below hands them units that share the repositories of an outer write unit.

A joined ``commit()`` does **not** make anything durable. Only the owner of the
outer unit commits, rolls back and closes. Never use this for request handling.

A joined unit cannot roll back its own part, so every failure makes the whole
transaction rollback-only. Leaving the factory block then raises, which keeps
the caller from reaching its commit even if it swallowed the original error.
"""

from types import TracebackType
from typing import Self

from app.application.contracts.customer_repository import CustomerRepository
from app.application.contracts.order_repository import OrderRepository
from app.application.contracts.product_repository import ProductRepository
from app.application.contracts.unit_of_work import UnitOfWork
from app.application.seeding.contracts import SeedingError


class SeedTransactionAbortedError(SeedingError):
    """A joined operation failed, so the outer transaction must not commit."""

    def __init__(self) -> None:
        super().__init__("A seeding operation failed; the transaction is aborted.")


class JoiningUnitOfWorkFactory:
    """A ``UnitOfWorkFactory`` bound to an already active outer unit of work.

    It is usable only inside its own ``with`` block, and only once.
    """

    def __init__(self, outer: UnitOfWork) -> None:
        self._outer = outer
        self._entered = False
        self._open = False
        self._rollback_only = False

    def __enter__(self) -> Self:
        if self._entered:
            raise RuntimeError("The joining factory cannot be reused.")
        self._entered = self._open = True
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._open = False
        # An exception that is already propagating is not replaced.
        if exc is None and self._rollback_only:
            raise SeedTransactionAbortedError

    def read(self) -> UnitOfWork:
        self.ensure_usable()
        return _JoinedUnitOfWork(self, self._outer, write=False)

    def write(self) -> UnitOfWork:
        self.ensure_usable()
        return _JoinedUnitOfWork(self, self._outer, write=True)

    def ensure_open(self) -> None:
        if not self._open:
            raise RuntimeError("The joining factory is not active.")

    def ensure_usable(self) -> None:
        self.ensure_open()
        if self._rollback_only:
            raise SeedTransactionAbortedError

    def mark_rollback_only(self) -> None:
        self._rollback_only = True


class _JoinedUnitOfWork:
    """A view on the outer unit. It owns no session and no transaction."""

    def __init__(
        self, factory: JoiningUnitOfWorkFactory, outer: UnitOfWork, *, write: bool
    ) -> None:
        self._factory = factory
        self._outer = outer
        self._write = write
        self._active = False
        self._committed = False

    @property
    def customers(self) -> CustomerRepository:
        self._ensure_repositories_usable()
        return self._outer.customers

    @property
    def products(self) -> ProductRepository:
        self._ensure_repositories_usable()
        return self._outer.products

    @property
    def orders(self) -> OrderRepository:
        self._ensure_repositories_usable()
        return self._outer.orders

    def __enter__(self) -> Self:
        self._factory.ensure_usable()
        if self._active:
            raise RuntimeError("The unit of work is already active.")
        self._active = True
        self._committed = False
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._active = False
        # A real unit would discard a write that was not committed.
        if exc is not None or (self._write and not self._committed):
            self._factory.mark_rollback_only()

    def commit(self) -> None:
        """Only record that the operation completed."""
        self._ensure_active()
        self._committed = True

    def rollback(self) -> None:
        self._ensure_active()
        self._factory.mark_rollback_only()

    def _ensure_active(self) -> None:
        self._factory.ensure_open()
        if not self._active:
            raise RuntimeError("The unit of work is not active.")

    def _ensure_repositories_usable(self) -> None:
        self._ensure_active()
        # A real unit would discard work done after its commit; here it would
        # silently become part of the outer transaction.
        if self._write and self._committed:
            raise RuntimeError("The unit of work is already committed.")
