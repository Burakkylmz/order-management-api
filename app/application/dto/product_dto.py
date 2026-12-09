from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.entities import Product


@dataclass(frozen=True)
class ProductDto:
    id: int
    name: str
    description: str | None
    price: Decimal
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, product: Product) -> ProductDto:
        if (
            product.id is None
            or product.created_at is None
            or product.updated_at is None
        ):
            raise ValueError("Only a persisted product can be converted to a DTO.")
        return cls(
            id=product.id,
            name=product.name,
            description=product.description,
            price=product.price,
            is_active=product.is_active,
            created_at=product.created_at,
            updated_at=product.updated_at,
        )
