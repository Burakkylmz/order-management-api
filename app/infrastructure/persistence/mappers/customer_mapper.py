from datetime import datetime

from app.domain.entities import Customer
from app.infrastructure.persistence.mappers.change_tracking import assign_changes
from app.infrastructure.persistence.mappers.timestamp_mapper import (
    from_storage,
    to_storage,
)
from app.infrastructure.persistence.models import CustomerModel


def to_entity(model: CustomerModel) -> Customer:
    return Customer(
        model.first_name,
        model.last_name,
        model.email,
        id=model.id,
        created_at=from_storage(model.created_at),
        updated_at=from_storage(model.updated_at),
    )


def new_model(customer: Customer, now: datetime) -> CustomerModel:
    stamp = to_storage(now)
    return CustomerModel(
        first_name=customer.first_name,
        last_name=customer.last_name,
        email=customer.email,
        created_at=stamp,
        updated_at=stamp,
    )


def apply_changes(model: CustomerModel, customer: Customer, now: datetime) -> bool:
    """Copy the entity state to the model. ``updated_at`` moves only on a change."""
    changed = assign_changes(
        model,
        {
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "email": customer.email,
        },
    )
    if changed:
        model.updated_at = to_storage(now)
    return changed
