from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import FakeClock
from tests.presentation.helpers import Api, assert_error

URL = "/api/v1/orders"


def test_create_returns_an_empty_draft_with_an_items_array(
    client: TestClient, api: Api
) -> None:
    customer = api.customer()

    response = client.post(URL, json={"customer_id": customer["id"]})

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "customer_id": customer["id"],
        "status": "DRAFT",
        "total_amount": "0.00",
        "items": [],
        "created_at": "2026-01-01T12:00:00Z",
        "updated_at": "2026-01-01T12:00:00Z",
    }


def test_create_requires_an_existing_customer(client: TestClient) -> None:
    assert_error(client.post(URL, json={"customer_id": 9}), 404, "CUSTOMER_NOT_FOUND")
    assert client.get(URL).json() == []


def test_get_includes_items_and_the_total(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])
    pen = api.product("Pen", "2.50")
    book = api.product("Book", "19.99")
    api.item(order["id"], pen["id"], 2)
    api.item(order["id"], book["id"], 3)

    body = client.get(f"{URL}/{order['id']}").json()

    assert body["total_amount"] == "64.97"
    assert [(i["product_id"], i["quantity"]) for i in body["items"]] == [
        (pen["id"], 2),
        (book["id"], 3),
    ]
    assert body["items"][0]["unit_price"] == "2.50"
    assert body["items"][0]["subtotal"] == "5.00"


def test_the_collection_excludes_items_but_the_detail_includes_them(
    client: TestClient, api: Api
) -> None:
    order = api.order(api.customer()["id"])
    api.item(order["id"], api.product()["id"], 2)

    listed = client.get(URL).json()
    detail = client.get(f"{URL}/{order['id']}").json()

    assert "items" not in listed[0]
    assert listed[0]["total_amount"] == "5.00"
    assert detail["items"] != []
    assert {k: v for k, v in detail.items() if k != "items"} == listed[0]


def test_put_changes_the_customer_of_a_draft(
    client: TestClient, api: Api, clock: FakeClock
) -> None:
    order = api.order(api.customer("ada@example.com")["id"])
    other = api.customer("grace@example.com")
    clock.advance()

    response = client.put(f"{URL}/{order['id']}", json={"customer_id": other["id"]})

    body = response.json()
    assert response.status_code == 200
    assert body["customer_id"] == other["id"]
    assert body["updated_at"] == "2026-01-01T12:01:00Z"
    assert "items" in body


def test_put_requires_an_existing_customer(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])

    response = client.put(f"{URL}/{order['id']}", json={"customer_id": 99})

    assert_error(response, 404, "CUSTOMER_NOT_FOUND")


def test_put_cannot_set_system_fields(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])

    for extra in ({"status": "CONFIRMED"}, {"total_amount": "1.00"}, {"items": []}):
        response = client.put(
            f"{URL}/{order['id']}", json={"customer_id": order["customer_id"], **extra}
        )
        assert_error(response, 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("customer_id", [0, -1, "1", 1.0, True, None, 2**63])
def test_invalid_customer_ids_are_422(client: TestClient, customer_id: object) -> None:
    response = client.post(URL, json={"customer_id": customer_id})

    assert_error(response, 422, "VALIDATION_ERROR")


def test_delete_a_draft_removes_its_items(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])
    api.item(order["id"], api.product()["id"])

    response = client.delete(f"{URL}/{order['id']}")

    assert (response.status_code, response.content) == (204, b"")
    assert_error(client.get(f"{URL}/{order['id']}"), 404, "ORDER_NOT_FOUND")


def test_unknown_order_is_404(client: TestClient) -> None:
    for call in (
        lambda: client.get(f"{URL}/9"),
        lambda: client.put(f"{URL}/9", json={"customer_id": 1}),
        lambda: client.delete(f"{URL}/9"),
        lambda: client.post(f"{URL}/9/confirm"),
    ):
        assert_error(call(), 404, "ORDER_NOT_FOUND")


def test_confirm_returns_the_complete_confirmed_order(
    client: TestClient, api: Api, clock: FakeClock
) -> None:
    order = api.order(api.customer()["id"])
    item = api.item(order["id"], api.product()["id"], 4)
    clock.advance()

    response = client.post(f"{URL}/{order['id']}/confirm")

    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "CONFIRMED"
    assert body["total_amount"] == "10.00"
    assert body["items"] == [item]
    assert body["updated_at"] == "2026-01-01T12:01:00Z"
    assert client.get(f"{URL}/{order['id']}").json() == body


def test_confirm_takes_no_request_body(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])
    api.item(order["id"], api.product()["id"])

    response = client.post(f"{URL}/{order['id']}/confirm", content=b"")

    assert response.status_code == 200


def test_an_empty_order_cannot_be_confirmed(client: TestClient, api: Api) -> None:
    order = api.order(api.customer()["id"])

    response = client.post(f"{URL}/{order['id']}/confirm")

    assert_error(response, 409, "ORDER_HAS_NO_ITEMS")
    assert client.get(f"{URL}/{order['id']}").json()["status"] == "DRAFT"


def test_a_confirmed_order_is_protected(client: TestClient, api: Api) -> None:
    customer = api.customer()
    other = api.customer("grace@example.com")
    order = api.order(customer["id"])
    api.item(order["id"], api.product()["id"])
    confirmed = client.post(f"{URL}/{order['id']}/confirm").json()

    for call in (
        lambda: client.post(f"{URL}/{order['id']}/confirm"),
        lambda: client.put(f"{URL}/{order['id']}", json={"customer_id": other["id"]}),
        lambda: client.delete(f"{URL}/{order['id']}"),
    ):
        assert_error(call(), 409, "ORDER_ALREADY_CONFIRMED")

    assert client.get(f"{URL}/{order['id']}").json() == confirmed


def test_order_update_checks_input_order_state_and_customer_in_that_order(
    client: TestClient, api: Api
) -> None:
    draft = api.order(api.customer()["id"])
    confirmed = api.order(1)
    api.item(confirmed["id"], api.product()["id"])
    client.post(f"{URL}/{confirmed['id']}/confirm")

    def put(order_id: int, body: dict[str, object]) -> Any:
        return client.put(f"{URL}/{order_id}", json=body)

    # 1. Invalid input wins, even over a missing order.
    assert_error(put(999, {"customer_id": 0}), 422, "VALIDATION_ERROR")
    # 2. The order must exist, even when the customer does not.
    assert_error(put(999, {"customer_id": 99}), 404, "ORDER_NOT_FOUND")
    # 3. A confirmed order is a conflict, even when the customer does not exist.
    assert_error(
        put(confirmed["id"], {"customer_id": 99}), 409, "ORDER_ALREADY_CONFIRMED"
    )
    # 4. Only then is the customer looked up.
    assert_error(put(draft["id"], {"customer_id": 99}), 404, "CUSTOMER_NOT_FOUND")
    assert client.get(f"{URL}/{confirmed['id']}").json()["customer_id"] == 1
