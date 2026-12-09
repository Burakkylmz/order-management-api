"""Failures below the API: locks, constraint violations and rollback, over HTTP."""

import logging
import sqlite3
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.application.services.order_service import OrderService
from app.domain.entities import Order
from app.infrastructure.configuration.settings import DatabaseSettings, Settings
from app.infrastructure.persistence.mappers import order_mapper
from app.main import create_app
from tests.conftest import FakeClock
from tests.presentation.helpers import Api, assert_error

SQL_MARKERS = ("INSERT", "SELECT", "UPDATE", "FOREIGN KEY", "sqlite", "[SQL")


def assert_no_internals(text: str) -> None:
    for marker in SQL_MARKERS:
        assert marker.lower() not in text.lower(), marker


# A real database lock ---------------------------------------------------------------


@pytest.fixture
def impatient_client(
    migrated_engine: object, database_url: str, clock: FakeClock
) -> Iterator[TestClient]:
    """An application that gives up on a lock after 50 ms instead of 5 s."""
    settings = Settings(database=DatabaseSettings(url=database_url, busy_timeout_ms=50))
    with TestClient(
        create_app(settings, clock=clock), raise_server_exceptions=False
    ) as client:
        yield client


def test_a_locked_database_is_503_and_recovers(
    impatient_client: TestClient, database_url: str
) -> None:
    path = database_url.removeprefix("sqlite:///")
    blocker = sqlite3.connect(path, isolation_level=None)
    blocker.execute("BEGIN IMMEDIATE")  # another process holds the write lock
    try:
        refused = impatient_client.post(
            "/api/v1/customers",
            json={"first_name": "A", "last_name": "B", "email": "a@example.com"},
        )
        readable = impatient_client.get("/api/v1/customers")
    finally:
        blocker.rollback()
        blocker.close()

    error = assert_error(refused, 503, "DATABASE_TEMPORARILY_UNAVAILABLE")
    assert_no_internals(refused.text)
    assert error["details"] == []
    assert (readable.status_code, readable.json()) == (200, [])  # readers still work
    # The lock is gone: the same request now succeeds, and only once.
    retry = impatient_client.post(
        "/api/v1/customers",
        json={"first_name": "A", "last_name": "B", "email": "a@example.com"},
    )
    assert retry.status_code == 201
    assert len(impatient_client.get("/api/v1/customers").json()) == 1


# Rollback ---------------------------------------------------------------------------


def test_a_failure_in_the_middle_of_an_operation_is_rolled_back_completely(
    client: TestClient, api: Api, monkeypatch: pytest.MonkeyPatch, clock: FakeClock
) -> None:
    """The item row is deleted first, then the order update fails. Nothing may stay."""
    order = api.order(api.customer()["id"])
    item = api.item(order["id"], api.product()["id"], 2)
    before = client.get(f"/api/v1/orders/{order['id']}").json()
    clock.advance()

    def explode(*_args: Any, **_kwargs: Any) -> bool:
        raise RuntimeError("failure after the delete was flushed")

    monkeypatch.setattr(order_mapper, "apply_changes", explode)
    response = client.delete(f"/api/v1/orders/{order['id']}/items/{item['id']}")
    monkeypatch.undo()

    assert_error(response, 500, "INTERNAL_SERVER_ERROR")
    assert client.get(f"/api/v1/orders/{order['id']}").json() == before
    # The application is healthy afterwards: the same request now works.
    assert (
        client.delete(f"/api/v1/orders/{order['id']}/items/{item['id']}").status_code
        == 204
    )


# Constraint violations --------------------------------------------------------------


def test_a_database_level_duplicate_item_is_409_and_changes_nothing(
    client: TestClient, api: Api, monkeypatch: pytest.MonkeyPatch
) -> None:
    order = api.order(api.customer()["id"])
    pen = api.product("Pen")
    first = api.item(order["id"], pen["id"], 2)
    before = client.get(f"/api/v1/orders/{order['id']}").json()
    original = Order.add_item

    def stale_add(self: Order, product: Any, quantity: int) -> Any:
        self._items.pop(product.id, None)  # the aggregate does not know the item
        return original(self, product, quantity)

    monkeypatch.setattr(Order, "add_item", stale_add)
    monkeypatch.setattr(order_mapper, "remove_dropped_items", lambda *_: False)
    response = client.post(
        f"/api/v1/orders/{order['id']}/items",
        json={"product_id": pen["id"], "quantity": 5},
    )
    monkeypatch.undo()

    assert_error(response, 409, "DUPLICATE_ORDER_ITEM")
    assert_no_internals(response.text)
    assert client.get(f"/api/v1/orders/{order['id']}").json() == before
    assert (
        client.get(f"/api/v1/orders/{order['id']}/items/{first['id']}").json() == first
    )


def test_an_unrecognized_integrity_error_is_a_generic_500(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A foreign key failure is not a known conflict, so it must not become a 409."""
    monkeypatch.setattr(
        OrderService, "_require_customer", staticmethod(lambda *_: None)
    )

    with caplog.at_level(logging.ERROR):
        response = client.post("/api/v1/orders", json={"customer_id": 99})

    error = assert_error(response, 500, "INTERNAL_SERVER_ERROR")
    assert error["message"] == "An unexpected error occurred."
    assert_no_internals(response.text)
    assert "[parameters:" not in caplog.text  # bound values stay out of the log
    assert client.get("/api/v1/orders").json() == []  # nothing was stored


def test_request_values_are_not_written_to_the_log_on_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = "private.person@example.com"

    def explode(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(client.app.state.customer_service, "create_customer", explode)  # type: ignore[attr-defined]
    with caplog.at_level(logging.DEBUG):
        response = client.post(
            "/api/v1/customers",
            json={"first_name": "A", "last_name": "B", "email": secret},
        )

    assert_error(response, 500, "INTERNAL_SERVER_ERROR")
    assert secret not in caplog.text
    assert secret not in response.text


# Precedence between the late item checks ---------------------------------------------


def test_late_item_checks_report_in_the_documented_order(
    client: TestClient, api: Api
) -> None:
    """product availability, then duplicate product, then item capacity."""
    order = api.order(api.customer()["id"])
    products = [api.product(f"P{n}", "1.00") for n in range(101)]
    for product in products[:100]:
        api.item(order["id"], product["id"])  # the order is now full
    url = f"/api/v1/orders/{order['id']}/items"

    def add(product_id: int) -> Any:
        return client.post(url, json={"product_id": product_id, "quantity": 1})

    # A new product on a full order: capacity.
    assert_error(add(products[100]["id"]), 409, "ORDER_ITEM_LIMIT_EXCEEDED")
    # A product already in the full order: duplicate wins over capacity.
    assert_error(add(products[0]["id"]), 409, "DUPLICATE_ORDER_ITEM")
    # The same product deactivated: availability wins over duplicate and capacity.
    client.put(
        f"/api/v1/products/{products[0]['id']}",
        json={"name": "P0", "description": None, "price": "1.00", "is_active": False},
    )
    assert_error(add(products[0]["id"]), 409, "PRODUCT_INACTIVE")
    assert len(client.get(url).json()) == 100
