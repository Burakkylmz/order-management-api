from datetime import datetime

from app.domain.entities import Order, OrderItem
from app.domain.enums import OrderStatus
from app.infrastructure.persistence.mappers.change_tracking import assign_changes
from app.infrastructure.persistence.mappers.money_mapper import (
    from_minor_units,
    to_minor_units,
)
from app.infrastructure.persistence.mappers.timestamp_mapper import (
    from_storage,
    to_storage,
)
from app.infrastructure.persistence.models import OrderItemModel, OrderModel


def to_entity(model: OrderModel) -> Order:
    """Restore the aggregate. Item identifiers and captured prices are kept."""
    return Order(
        model.customer_id,
        id=model.id,
        status=OrderStatus(model.status),
        items=[_item_to_entity(item) for item in model.items],
        created_at=from_storage(model.created_at),
        updated_at=from_storage(model.updated_at),
    )


def new_model(order: Order, now: datetime) -> OrderModel:
    stamp = to_storage(now)
    return OrderModel(
        customer_id=order.customer_id,
        status=order.status.value,
        total_amount_minor=to_minor_units(order.total_amount),
        created_at=stamp,
        updated_at=stamp,
        items=[_new_item_model(item) for item in order.items],
    )


def remove_dropped_items(model: OrderModel, order: Order) -> bool:
    """Remove stored items that are no longer part of the aggregate.

    Only items the aggregate dropped are removed. Items that are still part of
    it are never deleted and recreated (DEC-064).
    """
    kept_ids = {item.id for item in order.items if item.id is not None}
    dropped = [item for item in model.items if item.id not in kept_ids]
    for item_model in dropped:
        model.items.remove(item_model)
    return bool(dropped)


def apply_changes(
    model: OrderModel, order: Order, now: datetime, *, items_removed: bool = False
) -> bool:
    """Copy the aggregate state to the model.

    Existing items are updated in place by identifier and new items are added.
    ``updated_at`` moves only if the order or any of its items really changed.
    ``items_removed`` tells that :func:`remove_dropped_items` already removed some.
    """
    changed = items_removed
    changed |= assign_changes(
        model,
        {
            "customer_id": order.customer_id,
            "status": order.status.value,
            "total_amount_minor": to_minor_units(order.total_amount),
        },
    )
    stored_items = {item.id: item for item in model.items}
    for item in order.items:
        if item.id is None:
            model.items.append(_new_item_model(item))
            changed = True
            continue
        stored = stored_items.get(item.id)
        if stored is None:
            raise ValueError(f"Order item {item.id} is not part of order {model.id}.")
        changed |= assign_changes(
            stored,
            {
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price_minor": to_minor_units(item.unit_price),
                "subtotal_minor": to_minor_units(item.subtotal),
            },
        )
    if changed:
        model.updated_at = to_storage(now)
    return changed


def _item_to_entity(model: OrderItemModel) -> OrderItem:
    return OrderItem(
        product_id=model.product_id,
        quantity=model.quantity,
        unit_price=from_minor_units(model.unit_price_minor),
        id=model.id,
    )


def _new_item_model(item: OrderItem) -> OrderItemModel:
    return OrderItemModel(
        product_id=item.product_id,
        quantity=item.quantity,
        unit_price_minor=to_minor_units(item.unit_price),
        subtotal_minor=to_minor_units(item.subtotal),
    )
