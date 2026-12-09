import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.application.exceptions import DatabaseBusyError
from tests.presentation.helpers import Api, assert_error


class ExplodingService:
    """Stands in for a service whose every call fails with the given exception."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    def __getattr__(self, _name: str) -> object:
        def fail(*_args: object, **_kwargs: object) -> None:
            raise self._error

        return fail


def app_of(client: TestClient) -> FastAPI:
    app = client.app
    assert isinstance(app, FastAPI)
    return app


def test_unknown_routes_are_404_route_not_found(client: TestClient) -> None:
    for path in ("/nope", "/api/v1/nope", "/api/v2/customers", "/api/v1/orders/1/x"):
        assert_error(client.get(path), 404, "ROUTE_NOT_FOUND")


def test_a_missing_resource_is_not_a_missing_route(client: TestClient) -> None:
    assert_error(client.get("/api/v1/customers/1"), 404, "CUSTOMER_NOT_FOUND")


@pytest.mark.parametrize(
    ("method", "path", "allowed"),
    [
        ("PATCH", "/api/v1/customers", {"GET", "POST"}),
        ("DELETE", "/api/v1/products", {"GET", "POST"}),
        ("POST", "/api/v1/customers/1", {"GET", "PUT", "DELETE"}),
        ("GET", "/api/v1/orders/1/confirm", {"POST"}),
        ("PUT", "/api/v1/orders/1/items", {"GET", "POST"}),
        ("POST", "/health", {"GET"}),
    ],
)
def test_unsupported_methods_are_405_with_an_allow_header(
    client: TestClient, method: str, path: str, allowed: set[str]
) -> None:
    response = client.request(method, path)

    assert_error(response, 405, "METHOD_NOT_ALLOWED")
    advertised = {m.strip() for m in response.headers["allow"].split(",")}
    assert allowed <= advertised <= allowed | {"HEAD"}


def test_validation_errors_report_locations_without_the_submitted_values(
    client: TestClient,
) -> None:
    secret = "do-not-echo-this-value"
    response = client.post(
        "/api/v1/customers",
        json={"first_name": secret, "last_name": 5, "email": secret, "extra": secret},
    )

    error = assert_error(response, 422, "VALIDATION_ERROR")
    assert error["message"] == "Request validation failed."
    locations = {d["location"] for d in error["details"]}
    assert locations == {"body.last_name", "body.extra"}
    assert all(set(d) == {"location", "message", "type"} for d in error["details"])
    assert secret not in response.text
    assert '"input"' not in response.text
    assert '"ctx"' not in response.text


def test_malformed_json_is_a_validation_error(client: TestClient) -> None:
    response = client.post(
        "/api/v1/customers",
        content=b'{"first_name": ',
        headers={"content-type": "application/json"},
    )

    assert_error(response, 422, "VALIDATION_ERROR")


def test_a_missing_body_is_a_validation_error(client: TestClient) -> None:
    error = assert_error(client.post("/api/v1/customers"), 422, "VALIDATION_ERROR")

    assert error["details"][0]["location"] == "body"


def test_domain_messages_are_returned_but_not_internals(
    client: TestClient, api: Api
) -> None:
    order = api.order(api.customer()["id"])

    error = assert_error(
        client.post(f"/api/v1/orders/{order['id']}/confirm"), 409, "ORDER_HAS_NO_ITEMS"
    )

    assert error["details"] == []
    assert "Traceback" not in error["message"]


def test_a_busy_database_is_503(client: TestClient) -> None:
    app_of(client).state.customer_service = ExplodingService(DatabaseBusyError())

    response = client.get("/api/v1/customers")

    assert_error(response, 503, "DATABASE_TEMPORARILY_UNAVAILABLE")


def test_unexpected_failures_are_500_without_internal_details(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    leak = "SELECT secret FROM users WHERE password = 'hunter2'"
    app_of(client).state.customer_service = ExplodingService(RuntimeError(leak))

    with caplog.at_level(logging.ERROR):
        response = client.get("/api/v1/customers")

    error = assert_error(response, 500, "INTERNAL_SERVER_ERROR")
    assert error["message"] == "An unexpected error occurred."
    assert "hunter2" not in response.text and "SELECT" not in response.text
    assert "Traceback" not in response.text
    assert any(leak in str(record.exc_info) for record in caplog.records)  # logged


def test_errors_are_json(client: TestClient) -> None:
    for response in (client.get("/nope"), client.get("/api/v1/customers/0")):
        assert response.headers["content-type"] == "application/json"


def test_other_http_errors_use_the_error_contract(client: TestClient) -> None:
    app = app_of(client)

    @app.get("/teapot")
    def teapot() -> None:
        raise HTTPException(status_code=418, detail="secret detail")

    response = client.get("/teapot")

    error = assert_error(response, 418, "HTTP_ERROR")
    assert "secret detail" not in response.text
    assert error["details"] == []
