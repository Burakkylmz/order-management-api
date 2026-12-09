from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal

from app.domain.entities.order_item import OrderItem
from app.domain.entities.product import Product
from app.domain.enums.order_status import OrderStatus
from app.domain.exceptions import (
    DomainValidationError,
    DuplicateOrderItemError,
    OrderAlreadyConfirmedError,
    OrderHasNoItemsError,
    OrderItemLimitExceededError,
    OrderItemNotFoundError,
)
from app.domain.validation import (
    MAX_ORDER_ITEMS,
    require_identifier,
    require_optional_identifier,
    require_quantity,
)


class Order:
    """Aggregate root of an order and its items (DEC-006).

    All item changes go through the order. Items are addressed by product id,
    because a product can appear only once per order (DEC-016). The total is
    always calculated from the items, so it can never drift.
    """

    def __init__(
        self,
        customer_id: int,
        *,
        id: int | None = None,
        status: OrderStatus = OrderStatus.DRAFT,
        items: Iterable[OrderItem] = (),
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self._id = require_optional_identifier(id, "id")
        self._customer_id = require_identifier(customer_id, "customer_id")
        if not isinstance(status, OrderStatus):
            raise DomainValidationError("status must be an OrderStatus.")
        self._status = status
        self._items: dict[int, OrderItem] = {}
        for item in items:
            if item.product_id in self._items:
                raise DuplicateOrderItemError(item.product_id)
            self._items[item.product_id] = item
        if len(self._items) > MAX_ORDER_ITEMS:
            raise self._too_many_items()
        if status is OrderStatus.CONFIRMED and not self._items:
            raise DomainValidationError("A confirmed order must have items.")
        # Assigned by persistence. The domain never changes them.
        self.created_at = created_at
        self.updated_at = updated_at

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def customer_id(self) -> int:
        return self._customer_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def items(self) -> tuple[OrderItem, ...]:
        """A snapshot of the items. Changing it does not change the order."""
        return tuple(self._items.values())

    @property
    def total_amount(self) -> Decimal:
        return self.calculate_total()

    def calculate_total(self) -> Decimal:
        return sum((item.subtotal for item in self._items.values()), Decimal("0.00"))

    def add_item(self, product: Product, quantity: int) -> OrderItem:
        """Add a product, capturing its current price as the item's unit price.

        Whether the product exists and is active is checked by the application layer.
        """
        self._ensure_draft()
        if product.id is None:
            raise DomainValidationError(
                "The product must be persisted before it is ordered."
            )
        if product.id in self._items:
            raise DuplicateOrderItemError(product.id)
        if len(self._items) >= MAX_ORDER_ITEMS:
            raise self._too_many_items()
        item = OrderItem(
            product_id=product.id, quantity=quantity, unit_price=product.price
        )
        self._items[product.id] = item
        return item

    def update_item_quantity(self, product_id: int, quantity: int) -> OrderItem:
        """Replace an item's quantity. Its identity and captured price are preserved."""
        self._ensure_draft()
        require_quantity(quantity)
        updated = self._get_item(product_id).with_quantity(quantity)
        self._items[product_id] = updated
        return updated

    def remove_item(self, product_id: int) -> None:
        self._ensure_draft()
        self._get_item(product_id)
        del self._items[product_id]

    def change_customer(self, customer_id: int) -> None:
        self._ensure_draft()
        self._customer_id = require_identifier(customer_id, "customer_id")

    def confirm(self) -> None:
        """Move a non-empty draft order to CONFIRMED (not reversible in Phase 1)."""
        self._ensure_draft()
        if not self._items:
            raise OrderHasNoItemsError
        self._status = OrderStatus.CONFIRMED

    @staticmethod
    def _too_many_items() -> OrderItemLimitExceededError:
        return OrderItemLimitExceededError(MAX_ORDER_ITEMS)

    def _ensure_draft(self) -> None:
        if self._status is not OrderStatus.DRAFT:
            raise OrderAlreadyConfirmedError

    def _get_item(self, product_id: int) -> OrderItem:
        try:
            return self._items[product_id]
        except KeyError:
            raise OrderItemNotFoundError(product_id) from None
