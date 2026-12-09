from datetime import datetime

from app.domain.validation import require_optional_identifier, require_text

NAME_MAX_LENGTH = 100


class Customer:
    """A customer. Names are trimmed and must not be blank (FR-CUS)."""

    def __init__(
        self,
        first_name: str,
        last_name: str,
        email: str,
        *,
        id: int | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        self._id = require_optional_identifier(id, "id")
        self._first_name, self._last_name, self._email = self._validated(
            first_name, last_name, email
        )
        # Assigned by persistence. The domain never changes them.
        self.created_at = created_at
        self.updated_at = updated_at

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def first_name(self) -> str:
        return self._first_name

    @property
    def last_name(self) -> str:
        return self._last_name

    @property
    def email(self) -> str:
        return self._email

    def update_profile(self, first_name: str, last_name: str, email: str) -> None:
        """Replace the profile. Nothing changes if any value is invalid."""
        self._first_name, self._last_name, self._email = self._validated(
            first_name, last_name, email
        )

    @staticmethod
    def _validated(first_name: str, last_name: str, email: str) -> tuple[str, str, str]:
        # Email format and case-insensitive uniqueness are enforced outside the
        # entity (API validation and database). The normalization rule and a
        # maximum length are not approved yet (Q11, AQ-6), so none is applied here.
        return (
            require_text(
                first_name, "first_name", max_length=NAME_MAX_LENGTH, strip=True
            ),
            require_text(
                last_name, "last_name", max_length=NAME_MAX_LENGTH, strip=True
            ),
            require_text(email, "email"),
        )
