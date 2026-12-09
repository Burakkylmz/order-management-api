import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.conftest import FakeClock
from tests.presentation.helpers import Api, assert_error


def items_url(order_id: int, item_id: int | None = None) -> str:
    base = f"/api/v1/orders/{order_id}/items"
    return base if item_id is None else f"{base}/{item_id}"


@pytest.fixture
def order_id(api: Api) -> int:
    return int(api.order(api.customer()["id"])["id"])


def test_add_item_returns_201_and_captures_the_price(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.product("Pen", "2.50")

    response = client.post(
        items_url(order_id), json={"product_id": pen["id"], "quantity": 3}
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "order_id": order_id,
        "product_id": pen["id"],
        "quantity": 3,
        "unit_price": "2.50",
        "subtotal": "7.50",
    }


def test_price_changes_after_adding_do_not_affect_the_item(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.product("Pen", "2.50")
    item = api.item(order_id, pen["id"], 2)
    client.put(
        f"/api/v1/products/{pen['id']}",
        json={"name": "Pen", "description": None, "price": "99.00", "is_active": True},
    )

    stored = client.get(items_url(order_id, item["id"])).json()
    order = client.get(f"/api/v1/orders/{order_id}").json()

    assert (stored["unit_price"], stored["subtotal"]) == ("2.50", "5.00")
    assert order["total_amount"] == "5.00"
    # A second order sees the new price.
    other = api.order(order["customer_id"])
    assert api.item(other["id"], pen["id"])["unit_price"] == "99.00"


def test_list_and_get_items(client: TestClient, api: Api, order_id: int) -> None:
    first = api.item(order_id, api.product("Pen")["id"], 1)
    second = api.item(order_id, api.product("Book", "5.00")["id"], 2)

    assert client.get(items_url(order_id)).json() == [first, second]
    assert client.get(items_url(order_id, second["id"])).json() == second


def test_put_changes_only_the_quantity(
    client: TestClient, api: Api, order_id: int, clock: FakeClock
) -> None:
    item = api.item(order_id, api.product("Pen", "2.50")["id"], 1)
    clock.advance()

    response = client.put(items_url(order_id, item["id"]), json={"quantity": 4})

    assert response.status_code == 200
    assert response.json() == {**item, "quantity": 4, "subtotal": "10.00"}
    order = client.get(f"/api/v1/orders/{order_id}").json()
    assert order["total_amount"] == "10.00"
    assert order["updated_at"] == "2026-01-01T12:01:00Z"
    assert order["items"][0]["id"] == item["id"]


@pytest.mark.parametrize(
    "extra", [{"product_id": 2}, {"unit_price": "1.00"}, {"subtotal": "1.00"}]
)
def test_put_rejects_everything_except_the_quantity(
    client: TestClient, api: Api, order_id: int, extra: dict[str, object]
) -> None:
    item = api.item(order_id, api.product()["id"])

    response = client.put(
        items_url(order_id, item["id"]), json={"quantity": 2, **extra}
    )

    assert_error(response, 422, "VALIDATION_ERROR")


def test_put_requires_the_quantity(client: TestClient, api: Api, order_id: int) -> None:
    item = api.item(order_id, api.product()["id"])

    assert_error(
        client.put(items_url(order_id, item["id"]), json={}), 422, "VALIDATION_ERROR"
    )


def test_delete_removes_the_item_and_the_total_follows(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.item(order_id, api.product("Pen", "2.50")["id"], 2)
    api.item(order_id, api.product("Book", "5.00")["id"], 1)

    response = client.delete(items_url(order_id, pen["id"]))

    assert (response.status_code, response.content) == (204, b"")
    assert_error(
        client.get(items_url(order_id, pen["id"])), 404, "ORDER_ITEM_NOT_FOUND"
    )
    assert client.get(f"/api/v1/orders/{order_id}").json()["total_amount"] == "5.00"


def test_removing_the_last_item_resets_the_total(
    client: TestClient, api: Api, order_id: int
) -> None:
    item = api.item(order_id, api.product()["id"], 2)

    client.delete(items_url(order_id, item["id"]))

    order = client.get(f"/api/v1/orders/{order_id}").json()
    assert (order["total_amount"], order["items"]) == ("0.00", [])


def test_an_item_of_another_order_is_404_for_get_put_and_delete(
    client: TestClient, api: Api, order_id: int
) -> None:
    own = api.item(order_id, api.product("Pen")["id"], 1)
    other_order = api.order(1)
    foreign = api.item(other_order["id"], api.product("Book", "5.00")["id"], 2)

    for call in (
        lambda: client.get(items_url(order_id, foreign["id"])),
        lambda: client.put(items_url(order_id, foreign["id"]), json={"quantity": 9}),
        lambda: client.delete(items_url(order_id, foreign["id"])),
    ):
        assert_error(call(), 404, "ORDER_ITEM_NOT_FOUND")

    assert client.get(items_url(other_order["id"], foreign["id"])).json() == foreign
    assert client.get(items_url(order_id)).json() == [own]


def test_item_ownership_is_reported_before_the_confirmed_state(
    client: TestClient, api: Api, order_id: int
) -> None:
    api.item(order_id, api.product("Pen")["id"], 1)
    client.post(f"/api/v1/orders/{order_id}/confirm")
    draft = api.order(1)
    foreign = api.item(draft["id"], api.product("Book", "5.00")["id"], 1)

    assert_error(
        client.put(items_url(order_id, foreign["id"]), json={"quantity": 2}),
        404,
        "ORDER_ITEM_NOT_FOUND",
    )
    assert_error(
        client.delete(items_url(order_id, foreign["id"])), 404, "ORDER_ITEM_NOT_FOUND"
    )


def test_an_own_item_of_a_confirmed_order_is_a_state_conflict(
    client: TestClient, api: Api, order_id: int
) -> None:
    item = api.item(order_id, api.product()["id"], 1)
    client.post(f"/api/v1/orders/{order_id}/confirm")

    assert_error(
        client.put(items_url(order_id, item["id"]), json={"quantity": 2}),
        409,
        "ORDER_ALREADY_CONFIRMED",
    )
    assert_error(
        client.delete(items_url(order_id, item["id"])), 409, "ORDER_ALREADY_CONFIRMED"
    )
    assert client.get(items_url(order_id, item["id"])).json() == item


def test_add_item_checks_in_the_documented_order(
    client: TestClient, api: Api, order_id: int
) -> None:
    """input, order exists, draft, product exists, active, duplicate, capacity."""
    pen = api.product("Pen")
    gone = api.product("Gone", is_active=False)
    body = {"product_id": pen["id"], "quantity": 1}

    # 1. Invalid input wins over everything, even a missing order.
    assert_error(
        client.post(items_url(999), json={"product_id": 999, "quantity": 0}),
        422,
        "VALIDATION_ERROR",
    )
    # 2. The order must exist (before the product is looked at).
    assert_error(
        client.post(items_url(999), json={"product_id": 999, "quantity": 1}),
        404,
        "ORDER_NOT_FOUND",
    )
    # 3. The order must be a draft (before the product is looked at).
    api.item(order_id, pen["id"])
    client.post(f"/api/v1/orders/{order_id}/confirm")
    assert_error(
        client.post(items_url(order_id), json={"product_id": 999, "quantity": 1}),
        409,
        "ORDER_ALREADY_CONFIRMED",
    )
    # 4. The product must exist, 5. and be active.
    draft = api.order(1)["id"]
    assert_error(
        client.post(items_url(draft), json={"product_id": 999, "quantity": 1}),
        404,
        "PRODUCT_NOT_FOUND",
    )
    assert_error(
        client.post(items_url(draft), json={"product_id": gone["id"], "quantity": 1}),
        409,
        "PRODUCT_INACTIVE",
    )
    # 6. No duplicate product.
    api.item(draft, pen["id"])
    assert_error(client.post(items_url(draft), json=body), 409, "DUPLICATE_ORDER_ITEM")


def test_an_inactive_product_is_rejected_but_existing_items_stay(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.product("Pen")
    item = api.item(order_id, pen["id"])
    client.put(
        f"/api/v1/products/{pen['id']}",
        json={"name": "Pen", "description": None, "price": "2.50", "is_active": False},
    )

    assert client.get(items_url(order_id, item["id"])).json() == item
    other = api.order(1)["id"]
    assert_error(
        client.post(items_url(other), json={"product_id": pen["id"], "quantity": 1}),
        409,
        "PRODUCT_INACTIVE",
    )


@pytest.mark.parametrize("quantity", [0, -1, 10_001, 1.0, 2.5, "3", True, None])
def test_invalid_quantities_are_422_and_nothing_is_saved(
    client: TestClient, api: Api, order_id: int, quantity: object
) -> None:
    pen = api.product()

    response = client.post(
        items_url(order_id), json={"product_id": pen["id"], "quantity": quantity}
    )

    assert_error(response, 422, "VALIDATION_ERROR")
    assert client.get(items_url(order_id)).json() == []


def test_the_quantity_limits_are_inclusive(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.product("Pen", "1.00")
    other = api.product("Book", "1.00")

    assert api.item(order_id, pen["id"], 1)["subtotal"] == "1.00"
    assert api.item(order_id, other["id"], 10_000)["subtotal"] == "10000.00"


def test_missing_and_unknown_item_fields_are_422(
    client: TestClient, api: Api, order_id: int
) -> None:
    pen = api.product()

    for body in (
        {"quantity": 1},
        {"product_id": pen["id"]},
        {"product_id": pen["id"], "quantity": 1, "unit_price": "1.00"},
        {"product_id": pen["id"], "quantity": 1, "order_id": 1},
    ):
        assert_error(
            client.post(items_url(order_id), json=body), 422, "VALIDATION_ERROR"
        )


def test_the_101st_item_is_409_and_distinct_from_validation_errors(
    client: TestClient, api: Api, order_id: int, migrated_engine: Engine
) -> None:
    ids = [api.product(f"P{n}", "1.00")["id"] for n in range(101)]
    for product_id in ids[:100]:
        api.item(order_id, product_id)

    response = client.post(
        items_url(order_id), json={"product_id": ids[100], "quantity": 1}
    )

    assert_error(response, 409, "ORDER_ITEM_LIMIT_EXCEEDED")
    assert len(client.get(items_url(order_id)).json()) == 100
    with migrated_engine.connect() as connection:
        count = connection.execute(text("SELECT COUNT(*) FROM order_items")).scalar()
    assert count == 100


def test_unknown_order_for_every_item_route(client: TestClient) -> None:
    for call in (
        lambda: client.get(items_url(9)),
        lambda: client.get(items_url(9, 1)),
        lambda: client.put(items_url(9, 1), json={"quantity": 1}),
        lambda: client.delete(items_url(9, 1)),
    ):
        assert_error(call(), 404, "ORDER_NOT_FOUND")
