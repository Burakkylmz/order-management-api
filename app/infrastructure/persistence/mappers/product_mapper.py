from datetime import datetime

from app.domain.entities import Product
from app.infrastructure.persistence.mappers.change_tracking import assign_changes
from app.infrastructure.persistence.mappers.money_mapper import (
    from_minor_units,
    to_minor_units,
)
from app.infrastructure.persistence.mappers.timestamp_mapper import (
    from_storage,
    to_storage,
)
from app.infrastructure.persistence.models import ProductModel


def to_entity(model: ProductModel) -> Product:
    return Product(
        model.name,
        from_minor_units(model.price_minor),
        description=model.description,
        is_active=model.is_active,
        id=model.id,
        created_at=from_storage(model.created_at),
        updated_at=from_storage(model.updated_at),
    )


def new_model(product: Product, now: datetime) -> ProductModel:
    stamp = to_storage(now)
    return ProductModel(
        name=product.name,
        description=product.description,
        price_minor=to_minor_units(product.price),
        is_active=product.is_active,
        created_at=stamp,
        updated_at=stamp,
    )


def apply_changes(model: ProductModel, product: Product, now: datetime) -> bool:
    """Copy the entity state to the model. ``updated_at`` moves only on a change."""
    changed = assign_changes(
        model,
        {
            "name": product.name,
            "description": product.description,
            "price_minor": to_minor_units(product.price),
            "is_active": product.is_active,
        },
    )
    if changed:
        model.updated_at = to_storage(now)
    return changed
