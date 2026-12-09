import pytest
from fastapi.testclient import TestClient

from tests.presentation.helpers import Api, assert_error

COLLECTIONS = ["/api/v1/customers", "/api/v1/products", "/api/v1/orders"]


@pytest.fixture
def seeded(api: Api) -> None:
    """Three customers, three products and three orders (ids 1 to 3)."""
    for n in range(3):
        customer = api.customer(f"user{n}@example.com")
        api.product(f"Product {n}")
        api.order(customer["id"])


def ids(client: TestClient, url: str, query: str = "") -> list[int]:
    response = client.get(f"{url}{query}")
    assert response.status_code == 200, response.text
    return [row["id"] for row in response.json()]


@pytest.mark.parametrize("url", COLLECTIONS)
@pytest.mark.usefixtures("seeded")
class TestPagination:
    def test_defaults_return_everything_ordered_by_id(
        self, client: TestClient, url: str
    ) -> None:
        assert ids(client, url) == [1, 2, 3]

    def test_limit_and_offset_select_a_page(self, client: TestClient, url: str) -> None:
        assert ids(client, url, "?limit=2") == [1, 2]
        assert ids(client, url, "?limit=2&offset=2") == [3]
        assert ids(client, url, "?offset=1&limit=1") == [2]

    def test_an_offset_beyond_the_data_is_an_empty_array(
        self, client: TestClient, url: str
    ) -> None:
        response = client.get(f"{url}?offset=3")

        assert (response.status_code, response.json()) == (200, [])
        assert ids(client, url, f"?offset={2**63 - 1}") == []

    def test_boundary_values_are_accepted(self, client: TestClient, url: str) -> None:
        assert ids(client, url, "?limit=1") == [1]
        assert ids(client, url, "?limit=100&offset=0") == [1, 2, 3]

    @pytest.mark.parametrize(
        "query",
        [
            "?limit=0",
            "?limit=101",
            "?limit=-1",
            "?limit=abc",
            "?limit=",
            "?limit=1.5",
            "?offset=-1",
            "?offset=abc",
            f"?offset={2**63}",
        ],
    )
    def test_invalid_parameters_are_422(
        self, client: TestClient, url: str, query: str
    ) -> None:
        assert_error(client.get(f"{url}{query}"), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("url", COLLECTIONS)
def test_an_empty_collection_is_an_empty_array(client: TestClient, url: str) -> None:
    response = client.get(url)

    assert (response.status_code, response.json()) == (200, [])


def test_a_page_never_exceeds_the_maximum_limit(client: TestClient, api: Api) -> None:
    for n in range(101):
        api.product(f"P{n}")

    page = client.get("/api/v1/products?limit=100").json()
    rest = client.get("/api/v1/products?limit=100&offset=100").json()

    assert [p["id"] for p in page] == list(range(1, 101))
    assert [p["id"] for p in rest] == [101]
    assert len(client.get("/api/v1/products").json()) == 50  # default limit


def test_nested_item_collections_are_not_paginated(
    client: TestClient, api: Api
) -> None:
    order = api.order(api.customer()["id"])
    for n in range(3):
        api.item(order["id"], api.product(f"P{n}")["id"])

    items = client.get(f"/api/v1/orders/{order['id']}/items?limit=1&offset=2").json()

    assert len(items) == 3
