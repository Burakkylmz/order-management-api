from fastapi import APIRouter, Response

from app.presentation.api.dependencies import OrderServiceDep
from app.presentation.api.schemas.common import ResourceIdPath
from app.presentation.api.schemas.error_schema import error_responses
from app.presentation.api.schemas.order_item_schema import (
    OrderItemCreateRequest,
    OrderItemResponse,
    OrderItemUpdateRequest,
)

# Items exist only inside an order, so there is no top-level item route (DEC-015).
router = APIRouter(
    prefix="/orders/{order_id}/items",
    tags=["Order items"],
    responses=error_responses(404, 422, 500, 503),
)


@router.post("", status_code=201, responses=error_responses(409))
def add_item(
    order_id: ResourceIdPath, body: OrderItemCreateRequest, service: OrderServiceDep
) -> OrderItemResponse:
    """Add a product. Its current price is captured in the item."""
    item = service.add_item(order_id, body.product_id, body.quantity)
    return OrderItemResponse.model_validate(item)


@router.get("")
def list_items(
    order_id: ResourceIdPath, service: OrderServiceDep
) -> list[OrderItemResponse]:
    items = service.list_items(order_id)
    return [OrderItemResponse.model_validate(i) for i in items]


@router.get("/{item_id}")
def get_item(
    order_id: ResourceIdPath, item_id: ResourceIdPath, service: OrderServiceDep
) -> OrderItemResponse:
    return OrderItemResponse.model_validate(service.get_item(order_id, item_id))


@router.put("/{item_id}", responses=error_responses(409))
def update_item(
    order_id: ResourceIdPath,
    item_id: ResourceIdPath,
    body: OrderItemUpdateRequest,
    service: OrderServiceDep,
) -> OrderItemResponse:
    item = service.update_item_quantity(order_id, item_id, body.quantity)
    return OrderItemResponse.model_validate(item)


@router.delete(
    "/{item_id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(409),
)
def delete_item(
    order_id: ResourceIdPath, item_id: ResourceIdPath, service: OrderServiceDep
) -> None:
    service.remove_item(order_id, item_id)
