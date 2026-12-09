from datetime import datetime

from app.presentation.api.schemas.common import RequestModel, ResponseModel


class CustomerCreateRequest(RequestModel):
    first_name: str
    last_name: str
    email: str


class CustomerUpdateRequest(RequestModel):
    """PUT replaces every writable field, so all of them are required."""

    first_name: str
    last_name: str
    email: str


class CustomerResponse(ResponseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    created_at: datetime
    updated_at: datetime
