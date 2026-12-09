import pytest

from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)


@pytest.fixture
def customers(uow_factory: SqlAlchemyUnitOfWorkFactory) -> CustomerService:
    return CustomerService(uow_factory)


@pytest.fixture
def products(uow_factory: SqlAlchemyUnitOfWorkFactory) -> ProductService:
    return ProductService(uow_factory)


@pytest.fixture
def orders(uow_factory: SqlAlchemyUnitOfWorkFactory) -> OrderService:
    return OrderService(uow_factory)
