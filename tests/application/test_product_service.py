from decimal import Decimal

import pytest

from app.application.exceptions import ProductHasOrderItemsError, ProductNotFoundError
from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.domain.exceptions import BusinessLimitExceededError, DomainValidationError
from tests.conftest import FakeClock


def test_create_product(products: ProductService) -> None:
    created = products.create_product("Pen", Decimal("2.5"), description="Blue")

    assert created.id == 1
    assert (created.name, created.price, created.is_active) == (
        "Pen",
        Decimal("2.50"),
        True,
    )
    assert products.get_product(created.id) == created


@pytest.mark.parametrize(
    ("price", "error"),
    [
        (Decimal("0"), DomainValidationError),
        (Decimal("-1.00"), DomainValidationError),
        (Decimal("1.234"), DomainValidationError),
        (Decimal("1000000.00"), BusinessLimitExceededError),
    ],
)
def test_invalid_prices_are_rejected_and_nothing_is_created(
    products: ProductService, price: Decimal, error: type[Exception]
) -> None:
    with pytest.raises(error):
        products.create_product("Pen", price)

    assert products.list_products() == []


def test_the_maximum_price_is_accepted(products: ProductService) -> None:
    created = products.create_product("Gold", Decimal("999999.99"))

    assert products.get_product(created.id).price == Decimal("999999.99")


def test_unknown_product_is_reported(products: ProductService) -> None:
    with pytest.raises(ProductNotFoundError):
        products.get_product(5)


def test_list_products(products: ProductService) -> None:
    for n in range(3):
        products.create_product(f"P{n}", Decimal("1.00"))

    assert [p.name for p in products.list_products(limit=2)] == ["P0", "P1"]


def test_update_product_replaces_all_fields(
    products: ProductService, clock: FakeClock
) -> None:
    created = products.create_product("Pen", Decimal("2.50"), description="Blue")
    clock.advance()

    updated = products.update_product(
        created.id, "Pencil", Decimal("1.25"), description=None, is_active=False
    )

    assert (updated.name, updated.price, updated.description, updated.is_active) == (
        "Pencil",
        Decimal("1.25"),
        None,
        False,
    )
    assert updated.updated_at == clock.now


def test_failed_update_changes_nothing(products: ProductService) -> None:
    created = products.create_product("Pen", Decimal("2.50"))

    with pytest.raises(BusinessLimitExceededError):
        products.update_product(created.id, "Changed", Decimal("1000000.00"))

    assert products.get_product(created.id) == created


def test_availability_can_be_switched(
    products: ProductService, clock: FakeClock
) -> None:
    created = products.create_product("Pen", Decimal("2.50"))
    clock.advance()

    inactive = products.set_availability(created.id, False)
    assert inactive.is_active is False
    assert inactive.updated_at == clock.now

    clock.advance()
    unchanged = products.set_availability(created.id, False)
    assert unchanged.updated_at == inactive.updated_at

    assert products.set_availability(created.id, True).is_active is True


def test_delete_product(products: ProductService) -> None:
    created = products.create_product("Pen", Decimal("2.50"))

    products.delete_product(created.id)

    with pytest.raises(ProductNotFoundError):
        products.get_product(created.id)


def test_a_product_used_by_an_order_item_cannot_be_deleted(
    products: ProductService, customers: CustomerService, orders: OrderService
) -> None:
    customer = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    product = products.create_product("Pen", Decimal("2.50"))
    order = orders.create_order(customer.id)
    orders.add_item(order.id, product.id, 1)

    with pytest.raises(ProductHasOrderItemsError):
        products.delete_product(product.id)

    assert products.get_product(product.id) == product
