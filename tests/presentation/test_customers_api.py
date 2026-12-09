import pytest
from fastapi.testclient import TestClient

from tests.conftest import FakeClock
from tests.presentation.helpers import Api, assert_error

URL = "/api/v1/customers"
NEW = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}


def test_create_returns_201_with_the_system_fields(
    client: TestClient, clock: FakeClock
) -> None:
    response = client.post(URL, json=NEW)

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        **NEW,
        "created_at": "2026-01-01T12:00:00Z",
        "updated_at": "2026-01-01T12:00:00Z",
    }


def test_get_and_list(client: TestClient, api: Api) -> None:
    created = api.customer()

    assert client.get(f"{URL}/{created['id']}").json() == created
    assert client.get(URL).json() == [created]


def test_input_is_trimmed_and_the_email_is_stored_in_canonical_form(
    client: TestClient,
) -> None:
    response = client.post(
        URL,
        json={
            "first_name": " Ada ",
            "last_name": "Lovelace",
            "email": " ADA@Example.COM ",
        },
    )

    body = response.json()
    assert (body["first_name"], body["email"]) == ("Ada", "ada@example.com")


def test_put_replaces_all_fields_and_moves_updated_at(
    client: TestClient, api: Api, clock: FakeClock
) -> None:
    created = api.customer()
    clock.advance()

    response = client.put(
        f"{URL}/{created['id']}",
        json={
            "first_name": "Grace",
            "last_name": "Hopper",
            "email": "grace@example.com",
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert (body["first_name"], body["last_name"], body["email"]) == (
        "Grace",
        "Hopper",
        "grace@example.com",
    )
    assert body["created_at"] == created["created_at"]
    assert body["updated_at"] == "2026-01-01T12:01:00Z"


def test_put_without_changes_keeps_updated_at(
    client: TestClient, api: Api, clock: FakeClock
) -> None:
    created = api.customer()
    clock.advance()

    response = client.put(f"{URL}/{created['id']}", json=NEW)

    assert response.status_code == 200
    assert response.json() == created


@pytest.mark.parametrize("missing", ["first_name", "last_name", "email"])
def test_put_requires_every_writable_field(
    client: TestClient, api: Api, missing: str
) -> None:
    created = api.customer()
    body = {k: v for k, v in NEW.items() if k != missing}

    response = client.put(f"{URL}/{created['id']}", json=body)

    error = assert_error(response, 422, "VALIDATION_ERROR")
    assert error["details"][0]["location"] == f"body.{missing}"
    assert client.get(f"{URL}/{created['id']}").json() == created


def test_delete_returns_204_without_a_body(client: TestClient, api: Api) -> None:
    created = api.customer()

    response = client.delete(f"{URL}/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert_error(client.get(f"{URL}/{created['id']}"), 404, "CUSTOMER_NOT_FOUND")


def test_unknown_customer_is_404(client: TestClient) -> None:
    for call in (
        lambda: client.get(f"{URL}/9"),
        lambda: client.put(f"{URL}/9", json=NEW),
        lambda: client.delete(f"{URL}/9"),
    ):
        assert_error(call(), 404, "CUSTOMER_NOT_FOUND")


def test_duplicate_email_is_409_ignoring_case(client: TestClient, api: Api) -> None:
    api.customer("ada@example.com")

    response = client.post(URL, json={**NEW, "email": "ADA@EXAMPLE.COM"})

    assert_error(response, 409, "CUSTOMER_EMAIL_ALREADY_EXISTS")
    assert len(client.get(URL).json()) == 1


def test_update_to_the_email_of_another_customer_is_409(
    client: TestClient, api: Api
) -> None:
    api.customer("ada@example.com")
    other = api.customer("grace@example.com")

    response = client.put(
        f"{URL}/{other['id']}", json={**NEW, "email": "ada@example.com"}
    )

    assert_error(response, 409, "CUSTOMER_EMAIL_ALREADY_EXISTS")


def test_a_customer_with_orders_cannot_be_deleted(client: TestClient, api: Api) -> None:
    customer = api.customer()
    api.order(customer["id"])

    response = client.delete(f"{URL}/{customer['id']}")

    assert_error(response, 409, "CUSTOMER_HAS_ORDERS")
    assert client.get(f"{URL}/{customer['id']}").status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {**NEW, "email": "not-an-email"},
        {**NEW, "first_name": "   "},
        {**NEW, "last_name": ""},
        {**NEW, "first_name": "x" * 101},
        {**NEW, "email": 5},
        {**NEW, "first_name": None},
    ],
)
def test_invalid_values_are_422(client: TestClient, body: dict[str, object]) -> None:
    assert_error(client.post(URL, json=body), 422, "VALIDATION_ERROR")
    assert client.get(URL).json() == []


@pytest.mark.parametrize(
    "extra", [{"id": 5}, {"created_at": "2020-01-01T00:00:00Z"}, {"nickname": "x"}]
)
def test_unknown_and_system_fields_are_rejected(
    client: TestClient, extra: dict[str, object]
) -> None:
    response = client.post(URL, json={**NEW, **extra})

    error = assert_error(response, 422, "VALIDATION_ERROR")
    assert error["details"][0]["type"] == "extra_forbidden"


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc", "1.5", str(2**63)])
def test_invalid_path_identifiers_are_422(client: TestClient, bad_id: str) -> None:
    assert_error(client.get(f"{URL}/{bad_id}"), 422, "VALIDATION_ERROR")


def test_the_largest_sqlite_identifier_is_accepted(client: TestClient) -> None:
    assert_error(client.get(f"{URL}/{2**63 - 1}"), 404, "CUSTOMER_NOT_FOUND")
