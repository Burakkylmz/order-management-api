from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.infrastructure.configuration.settings import DatabaseSettings, Settings
from app.main import create_app

BUSINESS_OPERATIONS = {
    ("post", "/api/v1/customers"),
    ("get", "/api/v1/customers"),
    ("get", "/api/v1/customers/{customer_id}"),
    ("put", "/api/v1/customers/{customer_id}"),
    ("delete", "/api/v1/customers/{customer_id}"),
    ("post", "/api/v1/products"),
    ("get", "/api/v1/products"),
    ("get", "/api/v1/products/{product_id}"),
    ("put", "/api/v1/products/{product_id}"),
    ("delete", "/api/v1/products/{product_id}"),
    ("post", "/api/v1/orders"),
    ("get", "/api/v1/orders"),
    ("get", "/api/v1/orders/{order_id}"),
    ("put", "/api/v1/orders/{order_id}"),
    ("delete", "/api/v1/orders/{order_id}"),
    ("post", "/api/v1/orders/{order_id}/confirm"),
    ("post", "/api/v1/orders/{order_id}/items"),
    ("get", "/api/v1/orders/{order_id}/items"),
    ("get", "/api/v1/orders/{order_id}/items/{item_id}"),
    ("put", "/api/v1/orders/{order_id}/items/{item_id}"),
    ("delete", "/api/v1/orders/{order_id}/items/{item_id}"),
}


def test_health_reports_liveness_only(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_health_does_not_need_the_database(
    database_url: str, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """The database has no schema here, and liveness still succeeds."""
    app = create_app(Settings(database=DatabaseSettings(url=database_url)))

    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "healthy"}


def test_docs_pages_are_served(client: TestClient) -> None:
    swagger = client.get("/docs")
    redoc = client.get("/redoc")

    assert swagger.status_code == 200 and "swagger-ui" in swagger.text.lower()
    assert redoc.status_code == 200 and "redoc" in redoc.text.lower()


@pytest.fixture
def spec(client: TestClient) -> dict[str, Any]:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    return dict(response.json())


def test_openapi_documents_exactly_the_21_business_endpoints(
    spec: dict[str, Any],
) -> None:
    operations = {
        (method, path)
        for path, item in spec["paths"].items()
        for method in item
        if path.startswith("/api/v1")
    }

    assert operations == BUSINESS_OPERATIONS
    assert len(operations) == 21
    assert ("get", "/health") in {(m, p) for p, i in spec["paths"].items() for m in i}


def test_openapi_has_no_unapproved_endpoints(spec: dict[str, Any]) -> None:
    assert set(spec["paths"]) - {p for _, p in BUSINESS_OPERATIONS} == {"/health"}


def test_openapi_describes_summary_and_detail_orders_separately(
    spec: dict[str, Any],
) -> None:
    schemas = spec["components"]["schemas"]

    assert "items" not in schemas["OrderSummaryResponse"]["properties"]
    assert "items" in schemas["OrderDetailResponse"]["properties"]
    listing = spec["paths"]["/api/v1/orders"]["get"]["responses"]["200"]
    ref = listing["content"]["application/json"]["schema"]["items"]["$ref"]
    assert ref.endswith("OrderSummaryResponse")
    confirm = spec["paths"]["/api/v1/orders/{order_id}/confirm"]["post"]
    assert "requestBody" not in confirm
    assert confirm["responses"]["200"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("OrderDetailResponse")


def test_openapi_describes_money_as_strings_and_forbids_extra_fields(
    spec: dict[str, Any],
) -> None:
    schemas = spec["components"]["schemas"]

    assert schemas["ProductResponse"]["properties"]["price"]["type"] == "string"
    assert schemas["OrderItemResponse"]["properties"]["subtotal"]["type"] == "string"
    assert schemas["ProductCreateRequest"]["properties"]["price"]["type"] == "string"
    for name in (
        "ProductCreateRequest",
        "OrderItemCreateRequest",
        "OrderCreateRequest",
    ):
        assert schemas[name]["additionalProperties"] is False
    assert set(schemas["ProductUpdateRequest"]["required"]) == {
        "name",
        "description",
        "price",
        "is_active",
    }
    assert "is_active" not in schemas["ProductCreateRequest"].get("required", [])


def test_openapi_describes_the_error_contract_instead_of_the_framework_default(
    spec: dict[str, Any],
) -> None:
    schemas = spec["components"]["schemas"]
    post = spec["paths"]["/api/v1/customers"]["post"]["responses"]

    assert "HTTPValidationError" not in schemas
    assert post["422"]["content"]["application/json"]["schema"]["$ref"].endswith(
        "ErrorResponse"
    )
    assert {"401", "403"}.isdisjoint(post)
    assert set(schemas["ErrorResponse"]["properties"]) == {"error"}


def test_delete_operations_declare_204_without_content(spec: dict[str, Any]) -> None:
    for path, item in spec["paths"].items():
        if "delete" in item:
            assert "content" not in item["delete"]["responses"]["204"], path


def test_two_applications_do_not_share_state(
    migrated_engine: Engine, database_url: str, tmp_path_factory: pytest.TempPathFactory
) -> None:
    other_url = (
        f"sqlite:///{(tmp_path_factory.mktemp('other') / 'other.db').as_posix()}"
    )
    first = create_app(Settings(database=DatabaseSettings(url=database_url)))
    second = create_app(Settings(database=DatabaseSettings(url=other_url)))

    assert first.state.customer_service is not second.state.customer_service
    assert first.state.order_service is not second.state.order_service
