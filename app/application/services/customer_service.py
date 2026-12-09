from app.application.contracts.unit_of_work import UnitOfWork, UnitOfWorkFactory
from app.application.dto.customer_dto import CustomerDto
from app.application.email_normalization import normalize_email
from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    CustomerHasOrdersError,
    CustomerNotFoundError,
)
from app.domain.entities import Customer


class CustomerService:
    """Customer use cases. Every successful change is committed explicitly."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    def create_customer(
        self, first_name: str, last_name: str, email: str
    ) -> CustomerDto:
        # Static validation first, so invalid input never takes the write lock.
        customer = Customer(first_name, last_name, normalize_email(email))
        with self._uow_factory.write() as uow:
            if uow.customers.get_by_email(customer.email) is not None:
                raise CustomerEmailAlreadyExistsError
            saved = uow.customers.add(customer)
            uow.commit()
        return CustomerDto.from_entity(saved)

    def get_customer(self, customer_id: int) -> CustomerDto:
        with self._uow_factory.read() as uow:
            return CustomerDto.from_entity(self._get(uow, customer_id))

    def list_customers(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[CustomerDto]:
        with self._uow_factory.read() as uow:
            customers = uow.customers.list(limit=limit, offset=offset)
        return [CustomerDto.from_entity(c) for c in customers]

    def update_customer(
        self, customer_id: int, first_name: str, last_name: str, email: str
    ) -> CustomerDto:
        canonical_email = normalize_email(email)
        with self._uow_factory.write() as uow:
            customer = self._get(uow, customer_id)
            owner = uow.customers.get_by_email(canonical_email)
            if owner is not None and owner.id != customer_id:
                raise CustomerEmailAlreadyExistsError
            customer.update_profile(first_name, last_name, canonical_email)
            saved = uow.customers.update(customer)
            uow.commit()
        return CustomerDto.from_entity(saved)

    def delete_customer(self, customer_id: int) -> None:
        with self._uow_factory.write() as uow:
            self._get(uow, customer_id)
            if uow.customers.has_orders(customer_id):
                raise CustomerHasOrdersError(customer_id)
            uow.customers.delete(customer_id)
            uow.commit()

    @staticmethod
    def _get(uow: UnitOfWork, customer_id: int) -> Customer:
        customer = uow.customers.get_by_id(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer
