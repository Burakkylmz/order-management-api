from decimal import Decimal

import pytest

from app.application.dto.customer_dto import CustomerDto
from app.application.dto.order_dto import OrderDto, OrderItemDto
from app.application.dto.product_dto import ProductDto
from app.domain.entities import Customer, Order, OrderItem, Product


@pytest.mark.parametrize(
    "convert",
    [
        lambda: CustomerDto.from_entity(Customer("Ada", "Lovelace", "ada@example.com")),
        lambda: ProductDto.from_entity(Product("Pen", Decimal("1.00"))),
        lambda: OrderDto.from_entity(Order(1)),
        lambda: OrderItemDto.from_entity(
            OrderItem(product_id=1, quantity=1, unit_price=Decimal("1.00")), 1
        ),
    ],
    ids=["customer", "product", "order", "order item"],
)
def test_an_entity_that_was_never_stored_cannot_become_a_dto(convert: object) -> None:
    """DTOs describe stored state, so ids and timestamps must exist."""
    assert callable(convert)
    with pytest.raises(ValueError, match="persisted"):
        convert()
