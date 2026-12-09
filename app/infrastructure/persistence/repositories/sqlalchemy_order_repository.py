from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.application.exceptions import OrderNotFoundError
from app.domain.entities import Order
from app.domain.exceptions import DuplicateOrderItemError
from app.infrastructure.persistence.error_translation import is_duplicate_order_item
from app.infrastructure.persistence.mappers import order_mapper
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock
from app.infrastructure.persistence.models import OrderModel


class SqlAlchemyOrderRepository:
    """Persistence of the Order aggregate. It never commits.

    Items are persisted only through their order (DEC-053).
    """

    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, order_id: int) -> Order | None:
        statement = (
            select(OrderModel)
            .options(selectinload(OrderModel.items))
            .where(OrderModel.id == order_id)
        )
        model = self._session.scalars(statement).one_or_none()
        return None if model is None else order_mapper.to_entity(model)

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Order]:
        statement = (
            select(OrderModel)
            .options(selectinload(OrderModel.items))
            .order_by(OrderModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [order_mapper.to_entity(m) for m in self._session.scalars(statement)]

    def add(self, order: Order) -> Order:
        if order.id is not None:
            raise ValueError("The order is already persisted.")
        model = order_mapper.new_model(order, self._clock())
        self._session.add(model)
        self._flush()
        return self._restored(model)

    def update(self, order: Order) -> Order:
        """Persist the aggregate. Items are matched by identifier, not recreated."""
        model = self._require(order.id)
        removed = order_mapper.remove_dropped_items(model, order)
        if removed:
            # Delete first, so that re-adding a product cannot clash with its old row.
            self._flush()
        order_mapper.apply_changes(model, order, self._clock(), items_removed=removed)
        self._flush()
        return self._restored(model)

    def delete(self, order_id: int) -> None:
        """Delete the order. The database cascades to its items."""
        model = self._require(order_id)
        self._session.delete(model)
        self._session.flush()

    def _flush(self) -> None:
        """Write pending changes. A recognized duplicate item is translated.

        The domain already prevents duplicates, so this is a safety net. Any
        other integrity error is left alone and stays an unexpected failure.
        """
        try:
            self._session.flush()
        except IntegrityError as exc:
            if is_duplicate_order_item(exc):
                raise DuplicateOrderItemError from exc
            raise

    def _require(self, order_id: int | None) -> OrderModel:
        if order_id is None:
            raise ValueError("The order is not persisted.")
        statement = (
            select(OrderModel)
            .options(selectinload(OrderModel.items))
            .where(OrderModel.id == order_id)
        )
        model = self._session.scalars(statement).one_or_none()
        if model is None:
            raise OrderNotFoundError(order_id)
        return model

    def _restored(self, model: OrderModel) -> Order:
        # Reload the items so that they come back in identifier order.
        self._session.expire(model, ["items"])
        return order_mapper.to_entity(model)
