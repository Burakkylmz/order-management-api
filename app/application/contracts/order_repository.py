from collections.abc import Sequence
from typing import Protocol

from app.domain.entities import Order


class OrderRepository(Protocol):
    """Persistence contract for the Order aggregate, including its items.

    There is no separate item repository (DEC-053). ``update`` keeps the
    identifiers of existing items. Repositories never commit.
    """

    def get_by_id(self, order_id: int) -> Order | None: ...

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Order]:
        """Return orders, with their items, ordered by id."""
        ...

    def add(self, order: Order) -> Order: ...

    def update(self, order: Order) -> Order: ...

    def delete(self, order_id: int) -> None: ...
