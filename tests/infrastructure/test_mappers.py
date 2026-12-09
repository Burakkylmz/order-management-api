from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.infrastructure.persistence.mappers.money_mapper import (
    from_minor_units,
    to_minor_units,
)
from app.infrastructure.persistence.mappers.timestamp_mapper import (
    from_storage,
    to_storage,
)


@pytest.mark.parametrize(
    ("amount", "minor"),
    [
        ("1250.99", 125099),
        ("0.01", 1),
        ("0.00", 0),
        ("5.00", 500),
        ("5", 500),
        ("999999.99", 99_999_999),
        ("999999990000.00", 99_999_999_000_000),
    ],
)
def test_money_conversion_is_exact_in_both_directions(amount: str, minor: int) -> None:
    assert to_minor_units(Decimal(amount)) == minor
    assert from_minor_units(minor) == Decimal(amount)


def test_minor_units_come_back_with_two_decimal_places() -> None:
    assert str(from_minor_units(500)) == "5.00"
    assert str(from_minor_units(1)) == "0.01"
    assert str(from_minor_units(0)) == "0.00"


@pytest.mark.parametrize("amount", ["0.01", "19.99", "1250.99", "999999.99", "0.10"])
def test_money_round_trip_returns_the_same_amount(amount: str) -> None:
    original = Decimal(amount)

    assert from_minor_units(to_minor_units(original)) == original


@pytest.mark.parametrize(
    "amount",
    [
        Decimal("0.001"),
        Decimal("1.005"),
        Decimal("NaN"),
        Decimal("Infinity"),
        1.5,
        "1.00",
    ],
)
def test_amounts_that_are_not_whole_minor_units_are_rejected(amount: object) -> None:
    with pytest.raises(ValueError):
        to_minor_units(amount)  # type: ignore[arg-type]


@pytest.mark.parametrize("minor", [1.5, "100", True, None])
def test_non_integer_minor_units_are_rejected(minor: object) -> None:
    with pytest.raises(ValueError):
        from_minor_units(minor)  # type: ignore[arg-type]


def test_aware_timestamps_are_stored_as_naive_utc() -> None:
    plus_three = timezone(timedelta(hours=3))
    local = datetime(2026, 5, 1, 15, 30, tzinfo=plus_three)

    stored = to_storage(local)

    assert stored == datetime(2026, 5, 1, 12, 30)
    assert stored.tzinfo is None


def test_naive_timestamps_are_not_accepted_for_storage() -> None:
    with pytest.raises(ValueError):
        to_storage(datetime(2026, 5, 1, 12, 30))


def test_stored_timestamps_are_restored_as_aware_utc() -> None:
    restored = from_storage(datetime(2026, 5, 1, 12, 30, 15, 123456))

    assert restored == datetime(2026, 5, 1, 12, 30, 15, 123456, tzinfo=UTC)
    assert restored.utcoffset() == timedelta(0)


def test_timestamp_round_trip_is_lossless() -> None:
    now = datetime(2026, 12, 9, 14, 43, 12, 555363, tzinfo=UTC)

    assert from_storage(to_storage(now)) == now


def test_a_stored_timestamp_that_carries_an_offset_is_converted_to_utc() -> None:
    local = datetime(2026, 5, 1, 15, 0, tzinfo=timezone(timedelta(hours=3)))

    assert from_storage(local) == datetime(2026, 5, 1, 12, 0, tzinfo=UTC)
    assert from_storage(local).utcoffset() == timedelta(0)
