import pytest

from app.domain.entities import Customer
from app.domain.exceptions import DomainValidationError


def test_names_are_trimmed() -> None:
    customer = Customer("  Ada ", " Lovelace  ", "ada@example.com")

    assert (customer.first_name, customer.last_name) == ("Ada", "Lovelace")


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_invalid_name_is_rejected(name: str) -> None:
    with pytest.raises(DomainValidationError):
        Customer(name, "Lovelace", "ada@example.com")


def test_failed_profile_update_keeps_the_current_profile() -> None:
    customer = Customer("Ada", "Lovelace", "ada@example.com")

    with pytest.raises(DomainValidationError):
        customer.update_profile("Grace", "   ", "grace@example.com")

    assert (customer.first_name, customer.email) == ("Ada", "ada@example.com")
