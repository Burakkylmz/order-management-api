"""Composition root: builds the infrastructure and wires the application services.

This is the only place that connects concrete implementations to the services.
"""

from dataclasses import dataclass

from sqlalchemy import Engine

from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.infrastructure.configuration.settings import Settings
from app.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock, utc_now
from app.infrastructure.persistence.sqlalchemy_unit_of_work import (
    SqlAlchemyUnitOfWorkFactory,
)


@dataclass(frozen=True)
class Container:
    engine: Engine
    customer_service: CustomerService
    product_service: ProductService
    order_service: OrderService


def build_container(settings: Settings, clock: Clock = utc_now) -> Container:
    """Create the engine and the services. Nothing is global, so every call is isolated.

    The database schema is not created here. It is managed by Alembic migrations.
    """
    engine = create_db_engine(settings.database)
    uow_factory = SqlAlchemyUnitOfWorkFactory(create_session_factory(engine), clock)
    return Container(
        engine=engine,
        customer_service=CustomerService(uow_factory),
        product_service=ProductService(uow_factory),
        order_service=OrderService(uow_factory),
    )
