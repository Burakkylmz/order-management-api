"""Application factory.

Run it with::

    uv run --locked uvicorn app.main:create_app --factory
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.bootstrap import build_container
from app.infrastructure.configuration.settings import Settings, load_settings
from app.infrastructure.persistence.mappers.timestamp_mapper import Clock, utc_now
from app.presentation.api.exception_handlers import register_exception_handlers
from app.presentation.api.routers import (
    customers,
    health,
    order_items,
    orders,
    products,
)

API_PREFIX = "/api/v1"


def create_app(settings: Settings | None = None, *, clock: Clock = utc_now) -> FastAPI:
    """Build an application.

    Without arguments the settings are loaded from the configuration files and
    the environment. Tests pass their own settings (and optionally a clock), so
    every application instance has its own database and no global state.
    """
    container = build_container(settings or load_settings(), clock)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        container.engine.dispose()

    app = FastAPI(
        title="Order Management API",
        version="1.0.0",
        description="Customers, products and orders with a draft and confirm flow.",
        lifespan=lifespan,
    )
    app.state.customer_service = container.customer_service
    app.state.product_service = container.product_service
    app.state.order_service = container.order_service

    register_exception_handlers(app)

    app.include_router(health.router)
    api = APIRouter(prefix=API_PREFIX)
    api.include_router(customers.router)
    api.include_router(products.router)
    api.include_router(orders.router)
    api.include_router(order_items.router)
    app.include_router(api)
    return app
