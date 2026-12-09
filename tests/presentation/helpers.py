from typing import Any

from fastapi.testclient import TestClient

Json = dict[str, Any]


class Api:
    """Small helpers that create resources and check that they were created."""

    def __init__(self, client: TestClient) -> None:
        self.client = client

    def customer(self, email: str = "ada@example.com") -> Json:
        response = self.client.post(
            "/api/v1/customers",
            json={"first_name": "Ada", "last_name": "Lovelace", "email": email},
        )
        assert response.status_code == 201, response.text
        return dict(response.json())

    def product(
        self, name: str = "Pen", price: str = "2.50", *, is_active: bool = True
    ) -> Json:
        response = self.client.post(
            "/api/v1/products",
            json={"name": name, "price": price, "is_active": is_active},
        )
        assert response.status_code == 201, response.text
        return dict(response.json())

    def order(self, customer_id: int) -> Json:
        response = self.client.post("/api/v1/orders", json={"customer_id": customer_id})
        assert response.status_code == 201, response.text
        return dict(response.json())

    def item(self, order_id: int, product_id: int, quantity: int = 1) -> Json:
        response = self.client.post(
            f"/api/v1/orders/{order_id}/items",
            json={"product_id": product_id, "quantity": quantity},
        )
        assert response.status_code == 201, response.text
        return dict(response.json())


def assert_error(response: Any, status: int, code: str) -> Json:
    """Check the error contract and return the error object."""
    assert response.status_code == status, response.text
    body = response.json()
    assert set(body) == {"error"}
    error: Json = body["error"]
    assert set(error) == {"code", "message", "details"}
    assert error["code"] == code
    assert isinstance(error["message"], str) and error["message"]
    assert isinstance(error["details"], list)
    return error
