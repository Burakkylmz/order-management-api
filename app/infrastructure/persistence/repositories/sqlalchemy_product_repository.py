from collections.abc import Sequence

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.exceptions import ProductHasOrderItemsError, ProductNotFoundError
from app.domain.entities import Product
from app.infrastructure.persistence.error_translation import is_foreign_key_violation
from app.infrastructure.persistence.mappers import product_mapper
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock
from app.infrastructure.persistence.models import OrderItemModel, ProductModel


class SqlAlchemyProductRepository:
    """Product persistence on the Session of the Unit of Work. It never commits."""

    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get_by_id(self, product_id: int) -> Product | None:
        model = self._session.get(ProductModel, product_id)
        return None if model is None else product_mapper.to_entity(model)

    def list(self, *, limit: int | None = None, offset: int = 0) -> Sequence[Product]:
        statement = (
            select(ProductModel).order_by(ProductModel.id).limit(limit).offset(offset)
        )
        return [product_mapper.to_entity(m) for m in self._session.scalars(statement)]

    def add(self, product: Product) -> Product:
        if product.id is not None:
            raise ValueError("The product is already persisted.")
        model = product_mapper.new_model(product, self._clock())
        self._session.add(model)
        self._session.flush()
        return product_mapper.to_entity(model)

    def update(self, product: Product) -> Product:
        model = self._require(product.id)
        product_mapper.apply_changes(model, product, self._clock())
        self._session.flush()
        return product_mapper.to_entity(model)

    def delete(self, product_id: int) -> None:
        model = self._require(product_id)
        self._session.delete(model)
        try:
            self._session.flush()
        except IntegrityError as exc:
            if is_foreign_key_violation(exc):
                raise ProductHasOrderItemsError(product_id) from exc
            raise

    def has_order_items(self, product_id: int) -> bool:
        statement = select(exists().where(OrderItemModel.product_id == product_id))
        return bool(self._session.scalar(statement))

    def _require(self, product_id: int | None) -> ProductModel:
        if product_id is None:
            raise ValueError("The product is not persisted.")
        model = self._session.get(ProductModel, product_id)
        if model is None:
            raise ProductNotFoundError(product_id)
        return model
