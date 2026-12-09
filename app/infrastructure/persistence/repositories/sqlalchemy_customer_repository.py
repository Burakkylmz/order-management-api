from collections.abc import Sequence

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    CustomerHasOrdersError,
    CustomerNotFoundError,
)
from app.domain.entities import Customer
from app.infrastructure.persistence.error_translation import (
    is_customer_email_conflict,
    is_foreign_key_violation,
)
from app.infrastructure.persistence.mappers import customer_mapper
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock
from app.infrastructure.persistence.models import CustomerModel, OrderModel


class SqlAlchemyCustomerRepository:
    """Customer persistence on the Session of the Unit of Work. It never commits."""

    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, customer_id: int) -> Customer | None:
        model = self._session.get(CustomerModel, customer_id)
        return None if model is None else customer_mapper.to_entity(model)

    def get_by_email(self, email: str) -> Customer | None:
        """Find by canonical email. Stored emails are canonical."""
        model = self._session.scalars(
            select(CustomerModel).where(CustomerModel.email == email)
        ).one_or_none()
        return None if model is None else customer_mapper.to_entity(model)

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Customer]:
        statement = (
            select(CustomerModel).order_by(CustomerModel.id).limit(limit).offset(offset)
        )
        return [customer_mapper.to_entity(m) for m in self._session.scalars(statement)]

    def add(self, customer: Customer) -> Customer:
        if customer.id is not None:
            raise ValueError("The customer is already persisted.")
        model = customer_mapper.new_model(customer, self._clock())
        self._session.add(model)
        self._flush()
        return customer_mapper.to_entity(model)

    def update(self, customer: Customer) -> Customer:
        model = self._require(customer.id)
        customer_mapper.apply_changes(model, customer, self._clock())
        self._flush()
        return customer_mapper.to_entity(model)

    def delete(self, customer_id: int) -> None:
        model = self._require(customer_id)
        self._session.delete(model)
        try:
            self._session.flush()
        except IntegrityError as exc:
            if is_foreign_key_violation(exc):
                raise CustomerHasOrdersError(customer_id) from exc
            raise

    def has_orders(self, customer_id: int) -> bool:
        statement = select(exists().where(OrderModel.customer_id == customer_id))
        return bool(self._session.scalar(statement))

    def _require(self, customer_id: int | None) -> CustomerModel:
        if customer_id is None:
            raise ValueError("The customer is not persisted.")
        model = self._session.get(CustomerModel, customer_id)
        if model is None:
            raise CustomerNotFoundError(customer_id)
        return model

    def _flush(self) -> None:
        try:
            self._session.flush()
        except IntegrityError as exc:
            if is_customer_email_conflict(exc):
                raise CustomerEmailAlreadyExistsError from exc
            raise
