from decimal import Decimal

from app.application.contracts.unit_of_work import UnitOfWork, UnitOfWorkFactory
from app.application.dto.product_dto import ProductDto
from app.application.exceptions import ProductHasOrderItemsError, ProductNotFoundError
from app.domain.entities import Product


class ProductService:
    """Product use cases. Every successful change is committed explicitly."""

    def __init__(self, uow_factory: UnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    def create_product(
        self,
        name: str,
        price: Decimal,
        *,
        description: str | None = None,
        is_active: bool = True,
    ) -> ProductDto:
        product = Product(name, price, description=description, is_active=is_active)
        with self._uow_factory.write() as uow:
            saved = uow.products.add(product)
            uow.commit()
        return ProductDto.from_entity(saved)

    def get_product(self, product_id: int) -> ProductDto:
        with self._uow_factory.read() as uow:
            return ProductDto.from_entity(self._get(uow, product_id))

    def list_products(
        self, *, limit: int | None = None, offset: int = 0
    ) -> list[ProductDto]:
        with self._uow_factory.read() as uow:
            products = uow.products.list(limit=limit, offset=offset)
        return [ProductDto.from_entity(p) for p in products]

    def update_product(
        self,
        product_id: int,
        name: str,
        price: Decimal,
        *,
        description: str | None = None,
        is_active: bool = True,
    ) -> ProductDto:
        """Replace all product fields. Existing order items keep their price."""
        with self._uow_factory.write() as uow:
            product = self._get(uow, product_id)
            product.update_details(name, description)
            product.change_price(price)
            product.set_active(is_active)
            saved = uow.products.update(product)
            uow.commit()
        return ProductDto.from_entity(saved)

    def set_availability(self, product_id: int, is_active: bool) -> ProductDto:
        """Activate or deactivate a product. Existing order items are not affected."""
        with self._uow_factory.write() as uow:
            product = self._get(uow, product_id)
            product.set_active(is_active)
            saved = uow.products.update(product)
            uow.commit()
        return ProductDto.from_entity(saved)

    def delete_product(self, product_id: int) -> None:
        with self._uow_factory.write() as uow:
            self._get(uow, product_id)
            if uow.products.has_order_items(product_id):
                raise ProductHasOrderItemsError(product_id)
            uow.products.delete(product_id)
            uow.commit()

    @staticmethod
    def _get(uow: UnitOfWork, product_id: int) -> Product:
        product = uow.products.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)
        return product
