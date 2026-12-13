"""The form checks of ``JsonSeedDatasetLoader``, on small synthetic files.

Business rules are not the loader's job; the last group shows that it passes
them on to the domain and the services.
"""

import json
import re
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from app.application.seeding.contracts import SeedDatasetError
from app.application.seeding.dataset import (
    SeedCustomer,
    SeedDataset,
    SeedOrder,
    SeedOrderItem,
    SeedProduct,
)
from app.domain.enums import OrderStatus
from app.infrastructure.seeding.json_dataset_loader import JsonSeedDatasetLoader

SENTINEL = "zzsentinel value"
FILES = ("customers.json", "products.json", "orders.json")

Documents = dict[str, dict[str, Any]]
Change = Callable[[Documents], object]


def _documents() -> Documents:
    """One valid record of each kind."""
    customer = {
        "key": "cust-001",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
    }
    product = {
        "key": "prod-001",
        "name": "Pen",
        "description": None,
        "price": "2.50",
        "is_active": True,
    }
    order = {
        "key": "order-001",
        "customer": "cust-001",
        "status": "DRAFT",
        "items": [{"product": "prod-001", "quantity": 2}],
    }
    return {
        "customers.json": {"dataset_version": "1", "customers": [customer]},
        "products.json": {"dataset_version": "1", "products": [product]},
        "orders.json": {"dataset_version": "1", "orders": [order]},
    }


def _customer(documents: Documents) -> dict[str, Any]:
    return documents["customers.json"]["customers"][0]


def _product(documents: Documents) -> dict[str, Any]:
    return documents["products.json"]["products"][0]


def _order(documents: Documents) -> dict[str, Any]:
    return documents["orders.json"]["orders"][0]


def _item(documents: Documents) -> dict[str, Any]:
    return _order(documents)["items"][0]


def _write(directory: Path, documents: Documents) -> None:
    for name, document in documents.items():
        (directory / name).write_text(json.dumps(document), encoding="utf-8")


def _load(directory: Path, change: Change | None = None) -> SeedDataset:
    documents = _documents()
    if change is not None:
        change(documents)
    _write(directory, documents)
    return JsonSeedDatasetLoader(directory).load()


def _failure(directory: Path) -> str:
    """The error message. The original error, which holds content, is hidden."""
    with pytest.raises(SeedDatasetError) as caught:
        JsonSeedDatasetLoader(directory).load()
    error = caught.value
    assert error.__cause__ is None
    assert error.__suppress_context__ or error.__context__ is None
    return str(caught.value)


def _rejection(directory: Path, change: Change) -> str:
    documents = _documents()
    change(documents)
    _write(directory, documents)
    return _failure(directory)


# Accepted files


def test_a_valid_dataset_is_read_completely(tmp_path: Path) -> None:
    assert _load(tmp_path) == SeedDataset(
        version="1",
        customers=(SeedCustomer("cust-001", "Ada", "Lovelace", "ada@example.com"),),
        products=(SeedProduct("prod-001", "Pen", None, Decimal("2.50"), None, True),),
        orders=(
            SeedOrder(
                "order-001",
                "cust-001",
                OrderStatus.DRAFT,
                (SeedOrderItem("prod-001", 2),),
            ),
        ),
    )


def test_a_utf8_byte_order_mark_is_accepted(tmp_path: Path) -> None:
    for name, document in _documents().items():
        (tmp_path / name).write_text(json.dumps(document), encoding="utf-8-sig")

    assert JsonSeedDatasetLoader(tmp_path).load().version == "1"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda d: None, None),
        (lambda d: _product(d).update(previous_price=None), None),
        (lambda d: _product(d).update(previous_price="3.00"), "3.00"),
    ],
    ids=["absent", "null", "given"],
)
def test_previous_price_is_optional(
    tmp_path: Path, change: Change, expected: str | None
) -> None:
    product = _load(tmp_path, change).products[0]

    # Compared as text, so the number of decimal places is kept too.
    assert str(product.price) == "2.50"
    assert str(product.previous_price) == str(expected)


def test_a_dataset_version_may_have_twenty_characters(tmp_path: Path) -> None:
    def change(documents: Documents) -> None:
        for name in FILES:
            documents[name]["dataset_version"] = "v" * 20

    assert _load(tmp_path, change).version == "v" * 20


# Unreadable and malformed files


@pytest.mark.parametrize("name", FILES)
def test_a_missing_file_is_reported(tmp_path: Path, name: str) -> None:
    _write(tmp_path, _documents())
    (tmp_path / name).unlink()

    assert _failure(tmp_path) == f"{name}: the file cannot be read."


def test_a_directory_in_place_of_a_file_is_reported(tmp_path: Path) -> None:
    _write(tmp_path, _documents())
    (tmp_path / "orders.json").unlink()
    (tmp_path / "orders.json").mkdir()

    assert _failure(tmp_path) == "orders.json: the file cannot be read."


@pytest.mark.parametrize(
    "content",
    ['{"name": "\u00e7"}'.encode("latin-1"), "{}".encode("utf-16")],
    ids=["latin-1-byte", "utf-16"],
)
def test_another_encoding_is_reported(tmp_path: Path, content: bytes) -> None:
    _write(tmp_path, _documents())
    (tmp_path / "customers.json").write_bytes(content)

    assert _failure(tmp_path) == "customers.json: the file is not UTF-8."


@pytest.mark.parametrize(
    ("text", "where"),
    [("{", "line 1, column 2"), ('{\n  "a": 1,\n}', "line 2, column 9")],
    ids=["truncated", "trailing-comma"],
)
def test_malformed_json_names_the_position(
    tmp_path: Path, text: str, where: str
) -> None:
    _write(tmp_path, _documents())
    (tmp_path / "products.json").write_text(text, encoding="utf-8")

    assert _failure(tmp_path) == f"products.json: malformed JSON at {where}."


@pytest.mark.parametrize(
    "text",
    ["[" * 100_000, "1" * 10_000],
    ids=["too-deeply-nested", "too-large-number"],
)
def test_json_the_parser_cannot_hold_is_reported(tmp_path: Path, text: str) -> None:
    _write(tmp_path, _documents())
    (tmp_path / "orders.json").write_text(text, encoding="utf-8")

    # Depending on the Python build, the parser may or may not report a position.
    assert re.fullmatch(
        r"orders\.json: malformed JSON( at line \d+, column \d+)?\.",
        _failure(tmp_path),
    )


@pytest.mark.parametrize(
    ("original", "repeated"),
    [
        ('{"dataset_version"', '{"dataset_version": "1", "dataset_version"'),
        ('"quantity": 2', '"quantity": 2, "quantity": 3'),
    ],
    ids=["top-level", "nested"],
)
def test_a_repeated_property_is_rejected(
    tmp_path: Path, original: str, repeated: str
) -> None:
    _write(tmp_path, _documents())
    path = tmp_path / "orders.json"
    text = path.read_text(encoding="utf-8")
    assert original in text
    path.write_text(text.replace(original, repeated, 1), encoding="utf-8")

    assert _failure(tmp_path) == "orders.json: an object repeats a property."


# Structure and types


@pytest.mark.parametrize(
    ("change", "location"),
    [
        (lambda d: d["customers.json"].update(extra=1), "customers.json: extra"),
        (lambda d: _customer(d).update(extra=1), "customers.0.extra"),
        (lambda d: _product(d).update(extra=1), "products.0.extra"),
        (lambda d: _order(d).update(extra=1), "orders.0.extra"),
        (lambda d: _item(d).update(extra=1), "orders.0.items.0.extra"),
    ],
    ids=["file", "customer", "product", "order", "item"],
)
def test_an_unknown_property_is_rejected(
    tmp_path: Path, change: Change, location: str
) -> None:
    message = _rejection(tmp_path, change)

    assert location in message
    assert "Extra inputs are not permitted" in message


REQUIRED = [
    *(("customers.json", (name,)) for name in ("dataset_version", "customers")),
    *(("products.json", (name,)) for name in ("dataset_version", "products")),
    *(("orders.json", (name,)) for name in ("dataset_version", "orders")),
    *(
        ("customers.json", ("customers", 0, name))
        for name in ("key", "first_name", "last_name", "email")
    ),
    *(
        ("products.json", ("products", 0, name))
        for name in ("key", "name", "description", "price", "is_active")
    ),
    *(
        ("orders.json", ("orders", 0, name))
        for name in ("key", "customer", "status", "items")
    ),
    *(("orders.json", ("orders", 0, "items", 0, n)) for n in ("product", "quantity")),
]


@pytest.mark.parametrize(
    ("name", "path"),
    REQUIRED,
    ids=[".".join(str(part) for part in (n, *p)) for n, p in REQUIRED],
)
def test_a_missing_property_is_rejected(
    tmp_path: Path, name: str, path: tuple[str | int, ...]
) -> None:
    def change(documents: Documents) -> None:
        target: Any = documents[name]
        for part in path[:-1]:
            target = target[part]
        del target[path[-1]]

    location = ".".join(str(part) for part in path)

    assert _rejection(tmp_path, change) == f"{name}: {location}: Field required"


def test_a_file_must_hold_an_object(tmp_path: Path) -> None:
    _write(tmp_path, _documents())
    (tmp_path / "customers.json").write_text("[]", encoding="utf-8")

    assert _failure(tmp_path).startswith("customers.json: <root>: ")


def _rejected_values() -> list[Any]:
    cases: list[tuple[str, Callable[[Documents], dict[str, Any]], str, list[Any]]] = [
        ("quantity", _item, "orders.0.items.0.quantity", [True, 2.0, 1.5, "2", None]),
        ("price", _product, "products.0.price", [2.5, 250, True, None]),
        ("previous_price", _product, "products.0.previous_price", [3.5, 3, False]),
        (
            "price",
            _product,
            "products.0.price",
            ["", "-1.00", "+1", "1,50", "1.", ".5", "1e3", "NaN", "Infinity"]
            + [" 1.00", "1.00 ", "1.00\n", "١", "1" * 21, "1." + "0" * 21],
        ),
        ("status", _order, "orders.0.status", ["draft", "CANCELLED", 1]),
        ("is_active", _product, "products.0.is_active", [1, "true"]),
        ("key", _customer, "customers.0.key", ["", "a b", "x" * 51, 1]),
        ("first_name", _customer, "customers.0.first_name", [1, None]),
    ]
    return [
        pytest.param(record, field, value, location, id=f"{field}={value!r}"[:60])
        for field, record, location, values in cases
        for value in values
    ]


@pytest.mark.parametrize(("record", "field", "value", "location"), _rejected_values())
def test_a_value_of_the_wrong_form_is_rejected(
    tmp_path: Path,
    record: Callable[[Documents], dict[str, Any]],
    field: str,
    value: object,
    location: str,
) -> None:
    message = _rejection(tmp_path, lambda d: record(d).update({field: value}))

    assert f": {location}: " in message


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize(
    "version", ["", "v" * 21, 1, None], ids=["empty", "too-long", "number", "null"]
)
def test_an_invalid_dataset_version_is_rejected(
    tmp_path: Path, name: str, version: object
) -> None:
    message = _rejection(tmp_path, lambda d: d[name].update(dataset_version=version))

    assert message.startswith(f"{name}: dataset_version: ")


def test_only_the_first_five_errors_are_listed(tmp_path: Path) -> None:
    def change(documents: Documents) -> None:
        for number in range(7):
            _customer(documents)[f"extra_{number}"] = 1

    message = _rejection(tmp_path, change)

    assert message.count("Extra inputs") == 5
    assert message.endswith("; and 2 more")


# Consistency between records and files


@pytest.mark.parametrize("name", FILES)
def test_different_dataset_versions_are_rejected(tmp_path: Path, name: str) -> None:
    message = _rejection(tmp_path, lambda d: d[name].update(dataset_version="2"))

    assert message == "The seed files have different dataset_version."


@pytest.mark.parametrize("collection", ["customers", "products", "orders"])
def test_a_repeated_key_is_rejected(tmp_path: Path, collection: str) -> None:
    def change(documents: Documents) -> None:
        records = documents[f"{collection}.json"][collection]
        records.append(dict(records[0]))

    assert _rejection(tmp_path, change) == (
        f"{collection}.json: {collection}.1.key repeats an earlier key."
    )


def test_an_unresolved_customer_reference_is_rejected(tmp_path: Path) -> None:
    message = _rejection(tmp_path, lambda d: _order(d).update(customer="cust-999"))

    assert message == "orders.json: orders.0.customer matches no customer key."


def test_an_unresolved_product_reference_is_rejected(tmp_path: Path) -> None:
    message = _rejection(tmp_path, lambda d: _item(d).update(product="prod-999"))

    assert message == "orders.json: orders.0.items.0.product matches no product key."


# Submitted values


@pytest.mark.parametrize(
    "change",
    [
        lambda d: _customer(d).update(extra=SENTINEL),
        lambda d: _customer(d).update(key=SENTINEL),
        lambda d: _customer(d).update(first_name=[SENTINEL]),
        lambda d: _product(d).update(price=SENTINEL),
        lambda d: _product(d).update(is_active=SENTINEL),
        lambda d: _order(d).update(status=SENTINEL),
        lambda d: _order(d).update(customer=SENTINEL.replace(" ", "-")),
        lambda d: _item(d).update(product=SENTINEL.replace(" ", "-")),
        lambda d: _item(d).update(quantity=SENTINEL),
        lambda d: d["orders.json"].update(dataset_version=SENTINEL),
    ],
)
def test_a_submitted_value_is_not_in_the_message(
    tmp_path: Path, change: Change
) -> None:
    message = _rejection(tmp_path, change)

    assert "zzsentinel" not in message


# Business rules are applied later


@pytest.mark.parametrize(
    "change",
    [
        lambda d: _product(d).update(price="0.00"),
        lambda d: _product(d).update(price="1.999"),
        lambda d: _product(d).update(price="1000000.00"),
        lambda d: _product(d).update(name=""),
        lambda d: _customer(d).update(email="not an address"),
        lambda d: _item(d).update(quantity=0),
        lambda d: _item(d).update(quantity=-1),
        lambda d: _order(d).update(status="CONFIRMED", items=[]),
        lambda d: _order(d)["items"].append({"product": "prod-001", "quantity": 1}),
    ],
    ids=[
        "zero-price",
        "three-decimals",
        "price-over-limit",
        "blank-name",
        "invalid-email",
        "zero-quantity",
        "negative-quantity",
        "confirmed-without-items",
        "product-twice-in-an-order",
    ],
)
def test_business_rules_are_left_to_the_domain(tmp_path: Path, change: Change) -> None:
    assert _load(tmp_path, change).version == "1"
