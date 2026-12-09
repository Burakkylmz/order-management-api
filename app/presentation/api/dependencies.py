"""Dependency providers.

The services are built once by the composition root (``app.bootstrap``) and kept
on ``app.state``. The providers only hand them to the routers, so no router needs
to know how a service is constructed.
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query, Request

from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.presentation.api.schemas.common import SQLITE_MAX_INTEGER

DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 100


def get_customer_service(request: Request) -> CustomerService:
    service: CustomerService = request.app.state.customer_service
    return service


def get_product_service(request: Request) -> ProductService:
    service: ProductService = request.app.state.product_service
    return service


def get_order_service(request: Request) -> OrderService:
    service: OrderService = request.app.state.order_service
    return service


@dataclass(frozen=True)
class Page:
    offset: int
    limit: int


def get_page(
    offset: Annotated[int, Query(ge=0, le=SQLITE_MAX_INTEGER)] = 0,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_LIMIT)] = DEFAULT_PAGE_LIMIT,
) -> Page:
    return Page(offset=offset, limit=limit)


CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]
ProductServiceDep = Annotated[ProductService, Depends(get_product_service)]
OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
PageDep = Annotated[Page, Depends(get_page)]
