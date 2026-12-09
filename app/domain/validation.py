"""Small validation helpers shared by the domain entities.

Plain Python only. Monetary values are exact ``Decimal`` objects and are never
converted through ``float`` (DEC-011, DEC-033).
"""

from decimal import Decimal, InvalidOperation

from app.domain.exceptions import BusinessLimitExceededError, DomainValidationError

_CENT = Decimal("0.01")

# Hard safety limits (DEC-047). Currency is TRY.
MAX_PRICE = Decimal("999999.99")
MAX_QUANTITY = 10_000
MAX_ORDER_ITEMS = 100


def require_price(value: object, field: str = "price") -> Decimal:
    """Return ``value`` as a positive amount with exactly two decimal places.

    Values with more than two decimal places are rejected, never rounded.
    Values above ``MAX_PRICE`` are rejected as well.
    """
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise DomainValidationError(f"{field} must be a Decimal.")
    if not value.is_finite():
        raise DomainValidationError(f"{field} must be a finite number.")
    if value <= 0:
        raise DomainValidationError(f"{field} must be greater than zero.")
    try:
        exact = value.quantize(_CENT)
    except InvalidOperation:
        # Too many digits to represent: far above any allowed amount.
        raise BusinessLimitExceededError(
            f"{field} must not exceed {MAX_PRICE}."
        ) from None
    if exact != value:
        raise DomainValidationError(f"{field} must have at most two decimal places.")
    if exact > MAX_PRICE:
        raise BusinessLimitExceededError(f"{field} must not exceed {MAX_PRICE}.")
    return exact


def require_quantity(value: object, field: str = "quantity") -> int:
    """Return ``value`` if it is a strictly positive integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise DomainValidationError(f"{field} must be an integer.")
    if value < 1:
        raise DomainValidationError(f"{field} must be at least 1.")
    if value > MAX_QUANTITY:
        raise BusinessLimitExceededError(f"{field} must not exceed {MAX_QUANTITY}.")
    return value


def require_identifier(value: object, field: str) -> int:
    """Return ``value`` if it is a positive integer identifier (DEC-044)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DomainValidationError(f"{field} must be a positive integer.")
    return value


def require_optional_identifier(value: object, field: str) -> int | None:
    """Like :func:`require_identifier`, but ``None`` (not yet persisted) is allowed."""
    if value is None:
        return None
    return require_identifier(value, field)


def require_text(
    value: object, field: str, *, max_length: int | None = None, strip: bool = False
) -> str:
    """Return a non-empty string, optionally stripped, within ``max_length``."""
    if not isinstance(value, str):
        raise DomainValidationError(f"{field} must be a string.")
    text = value.strip() if strip else value
    if not text:
        raise DomainValidationError(f"{field} must not be empty.")
    if max_length is not None and len(text) > max_length:
        raise DomainValidationError(
            f"{field} must have at most {max_length} characters."
        )
    return text


def require_optional_text(value: object, field: str, *, max_length: int) -> str | None:
    """Return ``None`` or a string within ``max_length``."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise DomainValidationError(f"{field} must be a string.")
    if len(value) > max_length:
        raise DomainValidationError(
            f"{field} must have at most {max_length} characters."
        )
    return value
