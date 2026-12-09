from datetime import datetime
from decimal import Decimal

from app.domain.exceptions import DomainValidationError
from app.domain.validation import (
    require_optional_identifier,
    require_optional_text,
    require_price,
    require_text,
)

NAME_MAX_LENGTH = 150
DESCRIPTION_MAX_LENGTH = 1000


class Product:
    """A sellable product with a current price.

    Changing the price never affects existing order items (DEC-007).
    """

    def __init__(
        self,
        name: str,
        price: Decimal,
        *,
        description: str | None = None,
        is_active: bool = True,
        id: int | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self._id = require_optional_identifier(id, "id")
        self._name, self._description = self._validated_details(name, description)
        self._price = require_price(price, "price")
        self._is_active = self._validated_flag(is_active)
        # Assigned by persistence. The domain never changes them.
        self.created_at = created_at
        self.updated_at = updated_at

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str | None:
        return self._description

    @property
    def price(self) -> Decimal:
        return self._price

    @property
    def is_active(self) -> bool:
        return self._is_active

    def update_details(self, name: str, description: str | None) -> None:
        self._name, self._description = self._validated_details(name, description)

    def change_price(self, price: Decimal) -> None:
        self._price = require_price(price, "price")

    def set_active(self, is_active: bool) -> None:
        self._is_active = self._validated_flag(is_active)

    @staticmethod
    def _validated_details(
        name: str, description: str | None
    ) -> tuple[str, str | None]:
        # Whether a product name is trimmed is not approved yet (Q11),
        # so the name is kept as given.
        return (
            require_text(name, "name", max_length=NAME_MAX_LENGTH),
            require_optional_text(
                description, "description", max_length=DESCRIPTION_MAX_LENGTH
            ),
        )

    @staticmethod
    def _validated_flag(value: object) -> bool:
        if not isinstance(value, bool):
            raise DomainValidationError("is_active must be a boolean.")
        return value
