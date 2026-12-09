from collections.abc import Sequence
from typing import Protocol

from app.domain.entities import Customer


class CustomerRepository(Protocol):
    """Persistence contract for customers.

    ``add`` and ``update`` return the stored state, including generated
    identifiers and timestamps. Repositories never commit.
    """

    def get_by_id(self, customer_id: int) -> Customer | None: ...

    def get_by_email(self, email: str) -> Customer | None:
        """Find a customer by its canonical (normalized) email address."""
        ...

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Customer]:
        """Return customers ordered by id."""
        ...

    def add(self, customer: Customer) -> Customer: ...

    def update(self, customer: Customer) -> Customer: ...

    def delete(self, customer_id: int) -> None: ...

    def has_orders(self, customer_id: int) -> bool: ...
