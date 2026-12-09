"""Application exceptions.

They are framework-independent. The presentation layer will translate them into
HTTP responses later (DEC-062). Business-rule violations of the domain keep
using the exceptions in ``app.domain.exceptions``.
"""


class ApplicationError(Exception):
    """Base class for failures detected by the application layer."""


class EntityNotFoundError(ApplicationError):
    """A referenced resource does not exist."""


class CustomerNotFoundError(EntityNotFoundError):
    def __init__(self, customer_id: int) -> None:
        super().__init__(f"Customer {customer_id} was not found.")


class ProductNotFoundError(EntityNotFoundError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} was not found.")


class OrderNotFoundError(EntityNotFoundError):
    def __init__(self, order_id: int) -> None:
        super().__init__(f"Order {order_id} was not found.")


class ItemNotFoundInOrderError(EntityNotFoundError):
    """The item does not exist, or it belongs to a different order."""

    def __init__(self, order_id: int, item_id: int) -> None:
        super().__init__(f"Order {order_id} has no item {item_id}.")


class CustomerEmailAlreadyExistsError(ApplicationError):
    def __init__(self) -> None:
        super().__init__("A customer with this email address already exists.")


class CustomerHasOrdersError(ApplicationError):
    def __init__(self, customer_id: int) -> None:
        super().__init__(f"Customer {customer_id} has orders and cannot be deleted.")


class ProductHasOrderItemsError(ApplicationError):
    def __init__(self, product_id: int) -> None:
        super().__init__(
            f"Product {product_id} is used by order items and cannot be deleted."
        )


class ProductInactiveError(ApplicationError):
    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} is inactive.")


class DatabaseBusyError(ApplicationError):
    """The database stayed locked longer than the configured wait (temporary)."""

    def __init__(self) -> None:
        super().__init__("The database is temporarily unavailable.")
