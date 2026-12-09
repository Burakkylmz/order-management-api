from collections.abc import Sequence
from typing import Protocol

from app.domain.entities import Product


class ProductRepository(Protocol):
    """Persistence contract for products. Repositories never commit."""

    def get_by_id(self, product_id: int) -> Product | None: ...

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Product]:
        """Return products ordered by id."""
        ...

    def add(self, product: Product) -> Product: ...

    def update(self, product: Product) -> Product: ...

    def delete(self, product_id: int) -> None: ...

    def has_order_items(self, product_id: int) -> bool: ...
