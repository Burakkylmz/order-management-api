from fastapi import APIRouter, Response

from app.presentation.api.dependencies import OrderServiceDep, PageDep
from app.presentation.api.schemas.common import ResourceIdPath
from app.presentation.api.schemas.error_schema import error_responses
from app.presentation.api.schemas.order_schema import (
    OrderCreateRequest,
    OrderDetailResponse,
    OrderSummaryResponse,
    OrderUpdateRequest,
)

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
    responses=error_responses(422, 500, 503),
)


@router.post("", status_code=201, responses=error_responses(404))
def create_order(
    body: OrderCreateRequest, service: OrderServiceDep
) -> OrderDetailResponse:
    return OrderDetailResponse.model_validate(service.create_order(body.customer_id))


@router.get("")
def list_orders(service: OrderServiceDep, page: PageDep) -> list[OrderSummaryResponse]:
    """List orders without their items. Use the single-order endpoint for items."""
    orders = service.list_orders(limit=page.limit, offset=page.offset)
    return [OrderSummaryResponse.model_validate(o) for o in orders]


@router.get("/{order_id}", responses=error_responses(404))
def get_order(
    order_id: ResourceIdPath, service: OrderServiceDep
) -> OrderDetailResponse:
    return OrderDetailResponse.model_validate(service.get_order(order_id))


@router.put("/{order_id}", responses=error_responses(404, 409))
def update_order(
    order_id: ResourceIdPath, body: OrderUpdateRequest, service: OrderServiceDep
) -> OrderDetailResponse:
    order = service.change_order_customer(order_id, body.customer_id)
    return OrderDetailResponse.model_validate(order)


@router.delete(
    "/{order_id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(404, 409),
)
def delete_order(order_id: ResourceIdPath, service: OrderServiceDep) -> None:
    service.delete_order(order_id)


@router.post("/{order_id}/confirm", responses=error_responses(404, 409))
def confirm_order(
    order_id: ResourceIdPath, service: OrderServiceDep
) -> OrderDetailResponse:
    """Confirm a draft order that has at least one item. Takes no request body."""
    return OrderDetailResponse.model_validate(service.confirm_order(order_id))
