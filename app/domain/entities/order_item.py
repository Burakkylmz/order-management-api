from dataclasses import dataclass, replace
from decimal import Decimal

from app.domain.validation import (
    require_identifier,
    require_optional_identifier,
    require_price,
    require_quantity,
)


@dataclass(frozen=True)
class OrderItem:
    """One product line of an order.

    It is externally immutable. ``unit_price`` is the price captured when the
    product was added and never follows later product price changes (DEC-007).
    The parent :class:`Order` replaces an item to change its quantity (DEC-060).
    """

    product_id: int
    quantity: int
    unit_price: Decimal
    id: int | None = None

    def __post_init__(self) -> None:
        require_identifier(self.product_id, "product_id")
        require_quantity(self.quantity)
        require_optional_identifier(self.id, "id")
        # Normalizes the amount to two decimal places.
        object.__setattr__(
            self, "unit_price", require_price(self.unit_price, "unit_price")
        )

    @property
    def subtotal(self) -> Decimal:
        return self.unit_price * self.quantity

    def with_quantity(self, quantity: int) -> OrderItem:
        """Return a copy with a new quantity, keeping identity and price (DEC-017)."""
        return replace(self, quantity=quantity)
