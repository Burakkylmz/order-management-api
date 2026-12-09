"""Domain exceptions.

They describe business-rule violations only. They carry no HTTP or persistence
details; other layers translate them (DEC-051, DEC-062).
"""


class DomainError(Exception):
    """Base class for every business-rule violation raised by the domain."""


class DomainValidationError(DomainError):
    """A value is invalid, for example a non-positive price or quantity."""


class BusinessLimitExceededError(DomainValidationError):
    """A value exceeds a hard safety limit (DEC-047).

    It is a validation error. The API error code for limit violations is not
    approved yet (Q1), so it is kept distinguishable without deciding that.
    """


class OrderItemLimitExceededError(BusinessLimitExceededError):
    """The order already holds the maximum number of distinct items.

    This is a state conflict, unlike an invalid price or quantity, so it can be
    told apart from them although it shares their base class.
    """

    def __init__(self, maximum: int) -> None:
        super().__init__(f"An order can hold at most {maximum} distinct items.")


class OrderAlreadyConfirmedError(DomainError):
    """A confirmed order cannot be modified or confirmed again."""

    def __init__(self) -> None:
        super().__init__("A confirmed order cannot be modified.")


class OrderHasNoItemsError(DomainError):
    """An order without items cannot be confirmed."""

    def __init__(self) -> None:
        super().__init__("An order without items cannot be confirmed.")


class DuplicateOrderItemError(DomainError):
    """The product is already part of the order."""

    def __init__(self, product_id: int | None = None) -> None:
        # The id is unknown when the database detects the duplicate (the
        # constraint violation does not say which product it was).
        subject = "The product" if product_id is None else f"Product {product_id}"
        super().__init__(f"{subject} is already part of the order.")


class OrderItemNotFoundError(DomainError):
    """The order contains no item for the product."""

    def __init__(self, product_id: int) -> None:
        super().__init__(f"The order has no item for product {product_id}.")
