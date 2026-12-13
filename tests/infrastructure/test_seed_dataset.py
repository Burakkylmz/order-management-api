"""Regression contract of the shipped seed dataset, **version 1**.

Every expected number below is a literal. A change of ``config/seed`` that
breaks one of them is a new dataset: give it a new ``dataset_version`` and
update this contract deliberately.

The files are read with ``json`` and ``Decimal`` here, without the loader, the
domain or the services. The last tests seed a temporary database and compare
what was stored with the same literals and with the files.
"""

import json
import sqlite3
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine

from app.application.seeding.database_seeder import DatabaseSeeder
from app.infrastructure.persistence.database import create_session_factory
from app.infrastructure.persistence.sqlalchemy_seed_unit_of_work import (
    SqlAlchemySeedUnitOfWorkFactory,
)
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader
from tests.conftest import PROJECT_ROOT

SEED_DIRECTORY = PROJECT_ROOT / "config" / "seed"

ORDER_TOTALS = {
    "order-001": Decimal("15296.90"),
    "order-004": Decimal("4197.80"),
    "order-008": Decimal("16776.00"),
    "order-011": Decimal("7499.40"),
    "order-018": Decimal("2899.00"),
    "order-014": Decimal("0.00"),
}
ALL_ORDERS_TOTAL = Decimal("1073315.40")  # TRY


def _read(name: str) -> dict[str, Any]:
    return json.loads((SEED_DIRECTORY / f"{name}.json").read_text(encoding="utf-8-sig"))


CUSTOMERS: list[dict[str, Any]] = _read("customers")["customers"]
PRODUCTS: list[dict[str, Any]] = _read("products")["products"]
ORDERS: list[dict[str, Any]] = _read("orders")["orders"]
ITEMS = [item for order in ORDERS for item in order["items"]]


def _captured_price(product: dict[str, Any]) -> Decimal:
    """The price an order item of this dataset is meant to hold."""
    return Decimal(product.get("previous_price") or product["price"])


def test_the_three_files_have_dataset_version_1() -> None:
    versions = {
        _read(name)["dataset_version"] for name in ("customers", "products", "orders")
    }

    assert versions == {"1"}


def test_record_counts() -> None:
    assert (len(CUSTOMERS), len(PRODUCTS), len(ORDERS), len(ITEMS)) == (20, 30, 50, 150)


@pytest.mark.parametrize(
    ("records", "prefix"),
    [(CUSTOMERS, "cust"), (PRODUCTS, "prod"), (ORDERS, "order")],
    ids=["customers", "products", "orders"],
)
def test_keys_are_numbered_in_file_order(
    records: list[dict[str, Any]], prefix: str
) -> None:
    """The seeding CLI prints a record key only when it has this form."""
    expected = [f"{prefix}-{number:03d}" for number in range(1, len(records) + 1)]

    assert [record["key"] for record in records] == expected


def test_references_are_valid() -> None:
    customers = {c["key"] for c in CUSTOMERS}
    products = {p["key"] for p in PRODUCTS}

    assert {o["customer"] for o in ORDERS} <= customers
    assert {i["product"] for i in ITEMS} <= products
    for order in ORDERS:
        referenced = [i["product"] for i in order["items"]]
        assert len(referenced) == len(set(referenced)), order["key"]
    assert all(isinstance(i["quantity"], int) and i["quantity"] > 0 for i in ITEMS)


def test_sixteen_customers_have_orders_and_four_have_none() -> None:
    with_orders = {o["customer"] for o in ORDERS}

    assert len(with_orders) == 16
    assert len({c["key"] for c in CUSTOMERS} - with_orders) == 4


def test_customer_emails_are_unique_and_synthetic() -> None:
    emails = [c["email"] for c in CUSTOMERS]

    assert len({email.casefold() for email in emails}) == 20
    assert {email.rpartition("@")[2] for email in emails} == {"example.com"}


def test_product_availability_and_order_history() -> None:
    ordered = {i["product"] for i in ITEMS}
    inactive = [p["key"] for p in PRODUCTS if not p["is_active"]]

    assert len(PRODUCTS) - len(inactive) == 26
    assert len(inactive) == 4
    assert len([key for key in inactive if key in ordered]) == 2
    assert len([key for key in inactive if key not in ordered]) == 2


def test_five_products_have_a_historical_price() -> None:
    changed = [p for p in PRODUCTS if p.get("previous_price") is not None]

    assert len(changed) == 5
    assert all(Decimal(p["previous_price"]) != Decimal(p["price"]) for p in changed)


def test_prices_are_positive_with_two_decimals() -> None:
    prices = [p["price"] for p in PRODUCTS]
    prices += [p["previous_price"] for p in PRODUCTS if p.get("previous_price")]

    for price in prices:
        assert Decimal(price) > 0
        assert Decimal(price).as_tuple().exponent == -2, price


def test_order_statuses() -> None:
    statuses = Counter(o["status"] for o in ORDERS)
    empty = [o for o in ORDERS if not o["items"]]

    assert statuses == {"CONFIRMED": 32, "DRAFT": 18}
    assert len(empty) == 4
    assert {o["status"] for o in empty} == {"DRAFT"}


def test_order_totals_follow_from_the_files() -> None:
    prices = {p["key"]: _captured_price(p) for p in PRODUCTS}
    totals = {
        o["key"]: sum(
            (prices[i["product"]] * i["quantity"] for i in o["items"]), Decimal(0)
        )
        for o in ORDERS
    }

    assert {key: totals[key] for key in ORDER_TOTALS} == ORDER_TOTALS
    assert sum(totals.values()) == ALL_ORDERS_TOTAL


def test_the_loader_keeps_every_record_and_exact_prices() -> None:
    dataset = JsonSeedDatasetLoader(SEED_DIRECTORY).load()

    assert (len(dataset.customers), len(dataset.products)) == (20, 30)
    assert (len(dataset.orders), sum(len(o.items) for o in dataset.orders)) == (50, 150)
    assert [str(p.price) for p in dataset.products] == [p["price"] for p in PRODUCTS]


# What is stored after seeding


@pytest.fixture
def seeded(migrated_engine: Engine, database_url: str) -> Path:
    factory = SqlAlchemySeedUnitOfWorkFactory(create_session_factory(migrated_engine))
    DatabaseSeeder(factory, JsonSeedDatasetLoader(SEED_DIRECTORY)).run()
    return Path(database_url.removeprefix("sqlite:///"))


def _rows(database: Path, sql: str) -> list[tuple[Any, ...]]:
    with closing(sqlite3.connect(database)) as connection:
        return connection.execute(sql).fetchall()


def _money(minor_units: int) -> Decimal:
    return Decimal(minor_units).scaleb(-2)


def test_stored_order_totals_are_exact(seeded: Path) -> None:
    stored = _rows(seeded, "SELECT total_amount_minor FROM orders ORDER BY id")
    totals = {
        order["key"]: _money(total)
        for order, (total,) in zip(ORDERS, stored, strict=True)
    }

    assert {key: totals[key] for key in ORDER_TOTALS} == ORDER_TOTALS
    assert sum(totals.values()) == ALL_ORDERS_TOTAL


def test_stored_orders_belong_to_the_right_customers(seeded: Path) -> None:
    emails = {c["key"]: c["email"] for c in CUSTOMERS}

    stored = _rows(
        seeded,
        "SELECT c.email, o.status FROM orders o "
        "JOIN customers c ON c.id = o.customer_id ORDER BY o.id",
    )

    assert stored == [(emails[o["customer"]], o["status"]) for o in ORDERS]


def test_stored_items_have_the_right_product_quantity_and_price(seeded: Path) -> None:
    products = {p["key"]: p for p in PRODUCTS}
    expected = [
        (
            number,
            products[item["product"]]["name"],
            item["quantity"],
            _captured_price(products[item["product"]]),
        )
        for number, order in enumerate(ORDERS, start=1)
        for item in order["items"]
    ]

    stored = _rows(
        seeded,
        "SELECT i.order_id, p.name, i.quantity, i.unit_price_minor, "
        "i.subtotal_minor FROM order_items i "
        "JOIN products p ON p.id = i.product_id ORDER BY i.order_id, i.id",
    )

    assert [(o, n, q, _money(price)) for o, n, q, price, _ in stored] == expected
    assert all(subtotal == q * price for _, _, q, price, subtotal in stored)


def test_stored_products_have_the_current_price_and_availability(seeded: Path) -> None:
    stored = _rows(
        seeded, "SELECT name, price_minor, is_active FROM products ORDER BY id"
    )

    assert [(name, _money(price), bool(active)) for name, price, active in stored] == [
        (p["name"], Decimal(p["price"]), p["is_active"]) for p in PRODUCTS
    ]
