from app.application.contracts.unit_of_work import UnitOfWork, UnitOfWorkFactory
from app.application.dto.order_dto import OrderDto, OrderItemDto
from app.application.exceptions import (
    CustomerNotFoundError,
    ItemNotFoundInOrderError,
    OrderNotFoundError,
    ProductInactiveError,
    ProductNotFoundError,
)
from app.domain.entities import Order, OrderItem
from app.domain.enums import OrderStatus
from app.domain.exceptions import OrderAlreadyConfirmedError
from app.domain.validation import require_quantity


class OrderService:
    """Order and order item use cases.

    Items are managed through their order only (DEC-006). The service loads the
    aggregate, lets the domain apply the rule, and saves the aggregate back.
    Item identifiers are looked up inside the specified order, so an item of
    another order is never found.
    """

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    # Orders -----------------------------------------------------------------

    def create_order(self, customer_id: int) -> OrderDto:
        """Create an empty draft order for an existing customer."""
        order = Order(customer_id)
        with self._uow_factory.write() as uow:
            self._require_customer(uow, customer_id)
            saved = uow.orders.add(order)
            uow.commit()
        return OrderDto.from_entity(saved)

    def get_order(self, order_id: int) -> OrderDto:
        with self._uow_factory.read() as uow:
            return OrderDto.from_entity(self._get(uow, order_id))

    def list_orders(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[OrderDto]:
        with self._uow_factory.read() as uow:
            orders = uow.orders.list(limit=limit, offset=offset)
        return [OrderDto.from_entity(o) for o in orders]

    def change_order_customer(self, order_id: int, customer_id: int) -> OrderDto:
        """Update a draft order. The customer is the only editable order field.

        Checks run in this order: order exists, order is a draft, customer exists.
        """
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            if order.status is not OrderStatus.DRAFT:
                raise OrderAlreadyConfirmedError
            self._require_customer(uow, customer_id)
            order.change_customer(customer_id)
            saved = uow.orders.update(order)
            uow.commit()
        return OrderDto.from_entity(saved)

    def delete_order(self, order_id: int) -> None:
        """Delete a draft order together with its items."""
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            if order.status is not OrderStatus.DRAFT:
                raise OrderAlreadyConfirmedError
            uow.orders.delete(order_id)
            uow.commit()

    def confirm_order(self, order_id: int) -> OrderDto:
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            order.confirm()
            saved = uow.orders.update(order)
            uow.commit()
        return OrderDto.from_entity(saved)

    # Order items ---------------------------------------------------------------

    def add_item(self, order_id: int, product_id: int, quantity: int) -> OrderItemDto:
        """Add a product with its current price. The price is captured (DEC-007).

        Checks run in this order: order exists, order is a draft, product exists,
        product is active, then the domain rules (duplicate product, capacity).
        The quantity is validated before any of them.
        """
        require_quantity(quantity)
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            if order.status is not OrderStatus.DRAFT:
                raise OrderAlreadyConfirmedError
            product = uow.products.get_by_id(product_id)
            if product is None:
                raise ProductNotFoundError(product_id)
            if not product.is_active:
                raise ProductInactiveError(product_id)
            order.add_item(product, quantity)
            saved = uow.orders.update(order)
            uow.commit()
        item = next(i for i in saved.items if i.product_id == product_id)
        return OrderItemDto.from_entity(item, order_id)

    def get_item(self, order_id: int, item_id: int) -> OrderItemDto:
        with self._uow_factory.read() as uow:
            order = self._get(uow, order_id)
        return OrderItemDto.from_entity(self._find_item(order, item_id), order_id)

    def list_items(self, order_id: int) -> list[OrderItemDto]:
        with self._uow_factory.read() as uow:
            order = self._get(uow, order_id)
        return [OrderItemDto.from_entity(i, order_id) for i in order.items]

    def update_item_quantity(
        self, order_id: int, item_id: int, quantity: int
    ) -> OrderItemDto:
        """Change the quantity. The captured price is kept (DEC-017)."""
        require_quantity(quantity)
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            item = self._find_item(order, item_id)
            order.update_item_quantity(item.product_id, quantity)
            saved = uow.orders.update(order)
            uow.commit()
        updated = self._find_item(saved, item_id)
        return OrderItemDto.from_entity(updated, order_id)

    def remove_item(self, order_id: int, item_id: int) -> None:
        with self._uow_factory.write() as uow:
            order = self._get(uow, order_id)
            item = self._find_item(order, item_id)
            order.remove_item(item.product_id)
            uow.orders.update(order)
            uow.commit()

    # Helpers ---------------------------------------------------------------------

    @staticmethod
    def _get(uow: UnitOfWork, order_id: int) -> Order:
        order = uow.orders.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order

    @staticmethod
    def _require_customer(uow: UnitOfWork, customer_id: int) -> None:
        if uow.customers.get_by_id(customer_id) is None:
            raise CustomerNotFoundError(customer_id)

    @staticmethod
    def _find_item(order: Order, item_id: int) -> OrderItem:
        for item in order.items:
            if item.id == item_id:
                return item
        # `order.id` is set because the order comes from the repository.
        raise ItemNotFoundInOrderError(order.id or 0, item_id)
