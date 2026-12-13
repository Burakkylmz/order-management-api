"""The seed dataset as plain, framework-independent objects.

Records refer to each other by stable keys, never by database identifiers.
Business rules are not checked here; the domain and the services apply them.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.domain.enums import OrderStatus


@dataclass(frozen=True)
class SeedCustomer:
    key: str
    first_name: str
    last_name: str
    email: str


@dataclass(frozen=True)
class SeedProduct:
    """``price`` is the current price.

    When ``previous_price`` is set, the seeded order items capture it and the
    product is moved to ``price`` afterwards.
    """

    key: str
    name: str
    description: str | None
    price: Decimal
    previous_price: Decimal | None
    is_active: bool


@dataclass(frozen=True)
class SeedOrderItem:
    product_key: str
    quantity: int


@dataclass(frozen=True)
class SeedOrder:
    key: str
    customer_key: str
    status: OrderStatus
    items: tuple[SeedOrderItem, ...]


@dataclass(frozen=True)
class SeedDataset:
    version: str
    customers: tuple[SeedCustomer, ...]
    products: tuple[SeedProduct, ...]
    orders: tuple[SeedOrder, ...]
