from decimal import Decimal

import pytest

from app.domain.entities import Product
from app.domain.exceptions import DomainValidationError


def test_price_is_kept_with_two_decimal_places() -> None:
    assert Product("Pen", Decimal("10.5")).price == Decimal("10.50")


@pytest.mark.parametrize(
    "price",
    [
        Decimal("0"),
        Decimal("-1.00"),
        Decimal("0.001"),
        Decimal("1.234"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("1E+40"),
        10.5,
        10,
        "10.50",
        True,
    ],
)
def test_invalid_price_is_rejected(price: object) -> None:
    with pytest.raises(DomainValidationError):
        Product("Pen", price)  # type: ignore[arg-type]


def test_failed_price_change_keeps_the_current_price() -> None:
    product = Product("Pen", Decimal("10.00"))

    with pytest.raises(DomainValidationError):
        product.change_price(Decimal("0"))

    assert product.price == Decimal("10.00")


def test_price_change_is_applied() -> None:
    product = Product("Pen", Decimal("10.00"))

    product.change_price(Decimal("12.50"))

    assert product.price == Decimal("12.50")
