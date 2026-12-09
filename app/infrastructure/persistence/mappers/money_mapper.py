"""Exact conversion between ``Decimal`` amounts and integer minor units.

1250.99 TRY is stored as 125099 kuruş (DEC-032). Conversion never goes through
``float`` (DEC-033) and never rounds: an amount that is not a whole number of
minor units is an error.
"""

from decimal import Decimal

_MINOR_UNIT_EXPONENT = 2


def to_minor_units(amount: Decimal) -> int:
    if not isinstance(amount, Decimal) or not amount.is_finite():
        raise ValueError("amount must be a finite Decimal.")
    scaled = amount.scaleb(_MINOR_UNIT_EXPONENT)  # exact: only the exponent changes
    minor = int(scaled)
    if scaled != minor:
        raise ValueError(f"{amount} is not a whole number of minor units.")
    return minor


def from_minor_units(minor: int) -> Decimal:
    if isinstance(minor, bool) or not isinstance(minor, int):
        raise ValueError("minor units must be an integer.")
    return Decimal(minor).scaleb(-_MINOR_UNIT_EXPONENT)
