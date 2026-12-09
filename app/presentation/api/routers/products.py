from decimal import Decimal

from fastapi import APIRouter, Response

from app.presentation.api.dependencies import PageDep, ProductServiceDep
from app.presentation.api.schemas.common import ResourceIdPath
from app.presentation.api.schemas.error_schema import error_responses
from app.presentation.api.schemas.product_schema import (
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
)

router = APIRouter(
    prefix="/products",
    tags=["Products"],
    responses=error_responses(422, 500, 503),
)


@router.post("", status_code=201)
def create_product(
    body: ProductCreateRequest, service: ProductServiceDep
) -> ProductResponse:
    product = service.create_product(
        body.name,
        Decimal(body.price),
        description=body.description,
        is_active=body.is_active,
    )
    return ProductResponse.model_validate(product)


@router.get("")
def list_products(service: ProductServiceDep, page: PageDep) -> list[ProductResponse]:
    products = service.list_products(limit=page.limit, offset=page.offset)
    return [ProductResponse.model_validate(p) for p in products]


@router.get("/{product_id}", responses=error_responses(404))
def get_product(
    product_id: ResourceIdPath, service: ProductServiceDep
) -> ProductResponse:
    return ProductResponse.model_validate(service.get_product(product_id))


@router.put("/{product_id}", responses=error_responses(404))
def update_product(
    product_id: ResourceIdPath,
    body: ProductUpdateRequest,
    service: ProductServiceDep,
) -> ProductResponse:
    product = service.update_product(
        product_id,
        body.name,
        Decimal(body.price),
        description=body.description,
        is_active=body.is_active,
    )
    return ProductResponse.model_validate(product)


@router.delete(
    "/{product_id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(404, 409),
)
def delete_product(product_id: ResourceIdPath, service: ProductServiceDep) -> None:
    service.delete_product(product_id)
