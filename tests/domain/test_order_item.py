from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from app.domain.entities import OrderItem
from app.domain.exceptions import DomainValidationError


@pytest.mark.parametrize("quantity", [0, -1, 1.5, "2", True, None])
def test_invalid_quantity_is_rejected(quantity: object) -> None:
    with pytest.raises(DomainValidationError):
        OrderItem(product_id=1, quantity=quantity, unit_price=Decimal("5.00"))  # type: ignore[arg-type]


def test_subtotal_is_unit_price_times_quantity() -> None:
    item = OrderItem(product_id=1, quantity=3, unit_price=Decimal("19.99"))

    assert item.subtotal == Decimal("59.97")


def test_subtotal_is_exact_without_binary_floating_point_error() -> None:
    item = OrderItem(product_id=1, quantity=3, unit_price=Decimal("0.10"))

    assert item.subtotal == Decimal("0.30")


def test_with_quantity_keeps_identity_and_captured_price() -> None:
    item = OrderItem(product_id=1, quantity=1, unit_price=Decimal("5.00"), id=7)

    changed = item.with_quantity(4)

    assert (changed.id, changed.unit_price, changed.quantity) == (7, Decimal("5.00"), 4)
    assert item.quantity == 1


def test_with_invalid_quantity_is_rejected() -> None:
    item = OrderItem(product_id=1, quantity=1, unit_price=Decimal("5.00"))

    with pytest.raises(DomainValidationError):
        item.with_quantity(0)


def test_item_cannot_be_modified_from_outside() -> None:
    item = OrderItem(product_id=1, quantity=1, unit_price=Decimal("5.00"))

    with pytest.raises(FrozenInstanceError):
        item.quantity = 5  # type: ignore[misc]
