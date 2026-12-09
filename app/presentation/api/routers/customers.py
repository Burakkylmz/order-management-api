from fastapi import APIRouter, Response

from app.presentation.api.dependencies import CustomerServiceDep, PageDep
from app.presentation.api.schemas.common import ResourceIdPath
from app.presentation.api.schemas.customer_schema import (
    CustomerCreateRequest,
    CustomerResponse,
    CustomerUpdateRequest,
)
from app.presentation.api.schemas.error_schema import error_responses

router = APIRouter(
    prefix="/customers",
    tags=["Customers"],
    responses=error_responses(422, 500, 503),
)


@router.post("", status_code=201, responses=error_responses(409))
def create_customer(
    body: CustomerCreateRequest, service: CustomerServiceDep
) -> CustomerResponse:
    customer = service.create_customer(body.first_name, body.last_name, body.email)
    return CustomerResponse.model_validate(customer)


@router.get("")
def list_customers(
    service: CustomerServiceDep, page: PageDep
) -> list[CustomerResponse]:
    customers = service.list_customers(limit=page.limit, offset=page.offset)
    return [CustomerResponse.model_validate(c) for c in customers]


@router.get("/{customer_id}", responses=error_responses(404))
def get_customer(
    customer_id: ResourceIdPath, service: CustomerServiceDep
) -> CustomerResponse:
    return CustomerResponse.model_validate(service.get_customer(customer_id))


@router.put("/{customer_id}", responses=error_responses(404, 409))
def update_customer(
    customer_id: ResourceIdPath,
    body: CustomerUpdateRequest,
    service: CustomerServiceDep,
) -> CustomerResponse:
    customer = service.update_customer(
        customer_id, body.first_name, body.last_name, body.email
    )
    return CustomerResponse.model_validate(customer)


@router.delete(
    "/{customer_id}",
    status_code=204,
    response_class=Response,
    responses=error_responses(404, 409),
)
def delete_customer(customer_id: ResourceIdPath, service: CustomerServiceDep) -> None:
    service.delete_customer(customer_id)
