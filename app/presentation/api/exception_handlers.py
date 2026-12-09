"""Translate exceptions into the API error contract.

Every error body has the shape ``{"error": {"code", "message", "details"}}``.
Messages of application and domain exceptions are written by this project and
never contain SQL or submitted values. Unexpected exceptions are reported with a
fixed message only.
"""

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import Match

from app.application.exceptions import (
    CustomerEmailAlreadyExistsError,
    CustomerHasOrdersError,
    CustomerNotFoundError,
    DatabaseBusyError,
    ItemNotFoundInOrderError,
    OrderNotFoundError,
    ProductHasOrderItemsError,
    ProductInactiveError,
    ProductNotFoundError,
)
from app.domain.exceptions import (
    DomainValidationError,
    DuplicateOrderItemError,
    OrderAlreadyConfirmedError,
    OrderHasNoItemsError,
    OrderItemLimitExceededError,
    OrderItemNotFoundError,
)

logger = logging.getLogger(__name__)

# Exception class -> (HTTP status, error code). A handler is registered for each
# class. Starlette picks the most specific one, so the item capacity error wins
# over its base classes (a business limit is a DomainValidationError).
_MAPPED_ERRORS: dict[type[Exception], tuple[int, str]] = {
    CustomerNotFoundError: (404, "CUSTOMER_NOT_FOUND"),
    ProductNotFoundError: (404, "PRODUCT_NOT_FOUND"),
    OrderNotFoundError: (404, "ORDER_NOT_FOUND"),
    ItemNotFoundInOrderError: (404, "ORDER_ITEM_NOT_FOUND"),
    OrderItemNotFoundError: (404, "ORDER_ITEM_NOT_FOUND"),
    CustomerEmailAlreadyExistsError: (409, "CUSTOMER_EMAIL_ALREADY_EXISTS"),
    CustomerHasOrdersError: (409, "CUSTOMER_HAS_ORDERS"),
    ProductHasOrderItemsError: (409, "PRODUCT_HAS_ORDER_ITEMS"),
    ProductInactiveError: (409, "PRODUCT_INACTIVE"),
    OrderAlreadyConfirmedError: (409, "ORDER_ALREADY_CONFIRMED"),
    OrderHasNoItemsError: (409, "ORDER_HAS_NO_ITEMS"),
    DuplicateOrderItemError: (409, "DUPLICATE_ORDER_ITEM"),
    OrderItemLimitExceededError: (409, "ORDER_ITEM_LIMIT_EXCEEDED"),
    DomainValidationError: (422, "VALIDATION_ERROR"),
    DatabaseBusyError: (503, "DATABASE_TEMPORARILY_UNAVAILABLE"),
}


def error_response(
    status: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details or []}}
    return JSONResponse(status_code=status, content=body, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    for exc_type, (status, code) in _MAPPED_ERRORS.items():
        app.add_exception_handler(exc_type, _mapped_handler(status, code))

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Only the location, the message and the error type are reported. The
        # submitted value (``input``) and the error context are left out.
        details = [
            {
                "location": ".".join(str(part) for part in error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return error_response(
            422, "VALIDATION_ERROR", "Request validation failed.", details
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        # Raised by the router itself for unknown routes and unsupported methods.
        headers = dict(exc.headers) if exc.headers else None  # keeps ``Allow``
        if exc.status_code == 404:
            return error_response(
                404,
                "ROUTE_NOT_FOUND",
                "The requested route does not exist.",
                headers=headers,
            )
        if exc.status_code == 405:
            # Starlette reports only the first matching route's methods. GET and
            # POST of one path are separate routes, so collect them all.
            headers = {**(headers or {}), "Allow": _allowed_methods(request)}
            return error_response(
                405,
                "METHOD_NOT_ALLOWED",
                "The HTTP method is not allowed for this route.",
                headers=headers,
            )
        return error_response(
            exc.status_code,
            "HTTP_ERROR",
            "The request could not be processed.",
            headers=headers,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled exception", exc_info=exc)
        return error_response(
            500, "INTERNAL_SERVER_ERROR", "An unexpected error occurred."
        )


def _mapped_handler(
    status: int, code: str
) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    async def handle(_request: Request, exc: Exception) -> JSONResponse:
        return error_response(status, code, str(exc))

    return handle


_PROBED_METHODS = ("DELETE", "GET", "HEAD", "PATCH", "POST", "PUT")


def _allowed_methods(request: Request) -> str:
    """The methods the requested path supports, for the ``Allow`` header.

    Starlette reports only the first matching route's methods, but GET and POST
    of one path are separate routes. So each standard method is tried against the
    router, using only the public ``matches`` interface of the routes.
    """
    routes = request.app.router.routes
    allowed = [
        method
        for method in _PROBED_METHODS
        if any(
            route.matches({**request.scope, "method": method})[0] is Match.FULL
            for route in routes
        )
    ]
    return ", ".join(allowed)
