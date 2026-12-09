import pytest

from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    CustomerHasOrdersError,
    CustomerNotFoundError,
)
from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.domain.exceptions import DomainValidationError
from tests.conftest import FakeClock


def test_create_customer_stores_the_canonical_email(customers: CustomerService) -> None:
    created = customers.create_customer("  Ada ", "Lovelace", "  Ada@Example.COM ")

    assert created.id == 1
    assert (created.first_name, created.email) == ("Ada", "ada@example.com")
    assert customers.get_customer(created.id) == created


@pytest.mark.parametrize(
    "duplicate", ["ada@example.com", "ADA@EXAMPLE.COM", "  Ada@Example.com  "]
)
def test_duplicate_emails_are_rejected_regardless_of_case(
    customers: CustomerService, duplicate: str
) -> None:
    customers.create_customer("Ada", "Lovelace", "ada@example.com")

    with pytest.raises(CustomerEmailAlreadyExistsError):
        customers.create_customer("Other", "Person", duplicate)

    assert len(customers.list_customers()) == 1


def test_uniqueness_covers_unicode_case_differences(customers: CustomerService) -> None:
    customers.create_customer("A", "B", "Straße@example.com")

    with pytest.raises(CustomerEmailAlreadyExistsError):
        customers.create_customer("C", "D", "STRASSE@example.com")


def test_invalid_email_is_rejected_and_nothing_is_created(
    customers: CustomerService,
) -> None:
    with pytest.raises(DomainValidationError):
        customers.create_customer("Ada", "Lovelace", "not-an-email")

    assert customers.list_customers() == []


def test_invalid_name_is_rejected_and_nothing_is_created(
    customers: CustomerService,
) -> None:
    with pytest.raises(DomainValidationError):
        customers.create_customer("   ", "Lovelace", "ada@example.com")

    assert customers.list_customers() == []


def test_unknown_customer_is_reported(customers: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        customers.get_customer(42)


def test_list_customers_supports_paging(customers: CustomerService) -> None:
    for n in range(4):
        customers.create_customer("C", str(n), f"c{n}@example.com")

    assert [c.last_name for c in customers.list_customers(limit=2, offset=1)] == [
        "1",
        "2",
    ]


def test_update_customer(customers: CustomerService, clock: FakeClock) -> None:
    created = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    clock.advance()

    updated = customers.update_customer(created.id, "Ada", "King", "ADA@example.com")

    assert (updated.last_name, updated.email) == ("King", "ada@example.com")
    assert updated.created_at == created.created_at
    assert updated.updated_at == clock.now


def test_update_without_changes_keeps_updated_at(
    customers: CustomerService, clock: FakeClock
) -> None:
    created = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    clock.advance()

    same = customers.update_customer(created.id, "Ada", "Lovelace", "Ada@Example.com")

    assert same.updated_at == created.updated_at


def test_update_cannot_take_the_email_of_another_customer(
    customers: CustomerService,
) -> None:
    customers.create_customer("Ada", "Lovelace", "ada@example.com")
    grace = customers.create_customer("Grace", "Hopper", "grace@example.com")

    with pytest.raises(CustomerEmailAlreadyExistsError):
        customers.update_customer(grace.id, "Grace", "Hopper", "ADA@example.com")

    assert customers.get_customer(grace.id).email == "grace@example.com"


def test_failed_update_changes_nothing(
    customers: CustomerService, clock: FakeClock
) -> None:
    created = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    clock.advance()

    with pytest.raises(DomainValidationError):
        customers.update_customer(created.id, "Ada", "   ", "new@example.com")

    assert customers.get_customer(created.id) == created


def test_update_of_unknown_customer_is_reported(customers: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        customers.update_customer(7, "A", "B", "a@example.com")


def test_delete_customer(customers: CustomerService) -> None:
    created = customers.create_customer("Ada", "Lovelace", "ada@example.com")

    customers.delete_customer(created.id)

    with pytest.raises(CustomerNotFoundError):
        customers.get_customer(created.id)


def test_delete_of_unknown_customer_is_reported(customers: CustomerService) -> None:
    with pytest.raises(CustomerNotFoundError):
        customers.delete_customer(7)


def test_a_customer_with_orders_cannot_be_deleted(
    customers: CustomerService, orders: OrderService
) -> None:
    created = customers.create_customer("Ada", "Lovelace", "ada@example.com")
    orders.create_order(created.id)

    with pytest.raises(CustomerHasOrdersError):
        customers.delete_customer(created.id)

    assert customers.get_customer(created.id) == created
