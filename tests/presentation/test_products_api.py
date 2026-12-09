import pytest
from fastapi.testclient import TestClient

from tests.conftest import FakeClock
from tests.presentation.helpers import Api, assert_error

URL = "/api/v1/products"


def test_create_applies_defaults_and_formats_money(client: TestClient) -> None:
    response = client.post(URL, json={"name": "Pen", "price": "2.5"})

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Pen",
        "description": None,
        "price": "2.50",
        "is_active": True,
        "created_at": "2026-01-01T12:00:00Z",
        "updated_at": "2026-01-01T12:00:00Z",
    }


@pytest.mark.parametrize(
    ("sent", "returned"),
    [("1", "1.00"), ("0.01", "0.01"), ("10", "10.00"), ("999999.99", "999999.99")],
)
def test_money_is_returned_with_exactly_two_decimals(
    client: TestClient, sent: str, returned: str
) -> None:
    response = client.post(URL, json={"name": "P", "price": sent})

    assert response.json()["price"] == returned
    assert isinstance(response.json()["price"], str)


def test_get_list_and_inactive_creation(client: TestClient, api: Api) -> None:
    api.product("Pen")
    hidden = api.product("Old", "9.00", is_active=False)

    assert client.get(f"{URL}/{hidden['id']}").json() == hidden
    assert [p["name"] for p in client.get(URL).json()] == ["Pen", "Old"]
    assert hidden["is_active"] is False


def test_put_replaces_everything_including_availability(
    client: TestClient, api: Api, clock: FakeClock
) -> None:
    created = api.product("Pen", "2.50")
    clock.advance()

    response = client.put(
        f"{URL}/{created['id']}",
        json={"name": "Ink", "description": "Blue", "price": "3", "is_active": False},
    )

    body = response.json()
    assert response.status_code == 200
    assert (body["name"], body["description"], body["price"], body["is_active"]) == (
        "Ink",
        "Blue",
        "3.00",
        False,
    )
    assert body["updated_at"] == "2026-01-01T12:01:00Z"


def test_put_accepts_a_null_description(client: TestClient, api: Api) -> None:
    created = api.product()
    client.put(
        f"{URL}/{created['id']}",
        json={"name": "Pen", "description": "x", "price": "2.50", "is_active": True},
    )

    response = client.put(
        f"{URL}/{created['id']}",
        json={"name": "Pen", "description": None, "price": "2.50", "is_active": True},
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


@pytest.mark.parametrize("missing", ["name", "description", "price", "is_active"])
def test_put_requires_every_field_including_a_null_description_key(
    client: TestClient, api: Api, missing: str
) -> None:
    created = api.product()
    body = {"name": "Pen", "description": None, "price": "2.50", "is_active": True}
    del body[missing]

    response = client.put(f"{URL}/{created['id']}", json=body)

    error = assert_error(response, 422, "VALIDATION_ERROR")
    assert error["details"][0]["location"] == f"body.{missing}"


def test_delete_returns_204(client: TestClient, api: Api) -> None:
    created = api.product()

    response = client.delete(f"{URL}/{created['id']}")

    assert (response.status_code, response.content) == (204, b"")
    assert_error(client.get(f"{URL}/{created['id']}"), 404, "PRODUCT_NOT_FOUND")


def test_unknown_product_is_404(client: TestClient) -> None:
    body = {"name": "P", "description": None, "price": "1.00", "is_active": True}
    for call in (
        lambda: client.get(f"{URL}/9"),
        lambda: client.put(f"{URL}/9", json=body),
        lambda: client.delete(f"{URL}/9"),
    ):
        assert_error(call(), 404, "PRODUCT_NOT_FOUND")


def test_a_product_used_by_an_order_item_cannot_be_deleted(
    client: TestClient, api: Api
) -> None:
    product = api.product()
    order = api.order(api.customer()["id"])
    api.item(order["id"], product["id"])

    response = client.delete(f"{URL}/{product['id']}")

    assert_error(response, 409, "PRODUCT_HAS_ORDER_ITEMS")
    assert client.get(f"{URL}/{product['id']}").status_code == 200


@pytest.mark.parametrize(
    "price",
    [
        "0",
        "0.00",
        "0.001",
        "1.005",
        "1000000.00",
        "999999.991",
        "-1",
        "+1",
        "1e2",
        "1,000.00",
        " 1.00",
        "1_0",
        "NaN",
        "Infinity",
        "",
        ".5",
    ],
)
def test_invalid_money_strings_are_422_and_nothing_is_saved(
    client: TestClient, price: str
) -> None:
    response = client.post(URL, json={"name": "P", "price": price})

    assert_error(response, 422, "VALIDATION_ERROR")
    assert client.get(URL).json() == []


@pytest.mark.parametrize("price", [2.5, 2, True, None, ["2.50"]])
def test_money_must_be_sent_as_a_string(client: TestClient, price: object) -> None:
    assert_error(
        client.post(URL, json={"name": "P", "price": price}), 422, "VALIDATION_ERROR"
    )


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "price": "1.00"},
        {"name": "x" * 151, "price": "1.00"},
        {"name": "P", "price": "1.00", "description": "x" * 1001},
        {"name": "P", "price": "1.00", "is_active": "true"},
        {"name": "P", "price": "1.00", "is_active": 1},
    ],
)
def test_other_invalid_values_are_422(
    client: TestClient, body: dict[str, object]
) -> None:
    assert_error(client.post(URL, json=body), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("extra", [{"id": 1}, {"created_at": "2020-01-01T00:00:00Z"}])
def test_system_fields_are_rejected(
    client: TestClient, extra: dict[str, object]
) -> None:
    response = client.post(URL, json={"name": "P", "price": "1.00", **extra})

    assert_error(response, 422, "VALIDATION_ERROR")
