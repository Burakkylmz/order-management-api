"""Read the JSON seed files into a :class:`SeedDataset`.

Only the form is checked here: structure, types, unique keys and resolvable
references. Business rules belong to the domain and the application services.

Error messages name the file and the location, never the submitted value.
"""

import json
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.application.seeding.contracts import SeedDatasetError
from app.application.seeding.dataset import (
    SeedCustomer,
    SeedDataset,
    SeedOrder,
    SeedOrderItem,
    SeedProduct,
)
from app.domain.enums import OrderStatus

_Key = Annotated[str, Field(pattern=r"^\S+$", max_length=50)]
_Version = Annotated[str, Field(min_length=1, max_length=20)]
# The same money format the API accepts. Range and decimals are domain rules.
_Money = Annotated[str, Field(pattern=r"^[0-9]{1,20}(\.[0-9]{1,20})?$")]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class _Customer(_Strict):
    key: _Key
    first_name: str
    last_name: str
    email: str


class _Product(_Strict):
    key: _Key
    name: str
    description: str | None
    price: _Money
    previous_price: _Money | None = None
    is_active: bool


class _Item(_Strict):
    product: _Key
    quantity: int


class _Order(_Strict):
    key: _Key
    customer: _Key
    status: Literal["DRAFT", "CONFIRMED"]
    items: list[_Item]


class _CustomersFile(_Strict):
    dataset_version: _Version
    customers: list[_Customer]


class _ProductsFile(_Strict):
    dataset_version: _Version
    products: list[_Product]


class _OrdersFile(_Strict):
    dataset_version: _Version
    orders: list[_Order]


class JsonSeedDatasetLoader:
    """Loads ``customers.json``, ``products.json`` and ``orders.json``."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def load(self) -> SeedDataset:
        customers = self._parse("customers.json", _CustomersFile)
        products = self._parse("products.json", _ProductsFile)
        orders = self._parse("orders.json", _OrdersFile)

        version = customers.dataset_version
        if {products.dataset_version, orders.dataset_version} != {version}:
            raise SeedDatasetError("The seed files have different dataset_version.")

        customer_keys = _unique_keys("customers.json", "customers", customers.customers)
        product_keys = _unique_keys("products.json", "products", products.products)
        _unique_keys("orders.json", "orders", orders.orders)
        _check_references(orders.orders, customer_keys, product_keys)

        return SeedDataset(
            version=version,
            customers=tuple(
                SeedCustomer(c.key, c.first_name, c.last_name, c.email)
                for c in customers.customers
            ),
            products=tuple(
                SeedProduct(
                    key=p.key,
                    name=p.name,
                    description=p.description,
                    price=Decimal(p.price),
                    previous_price=(
                        None if p.previous_price is None else Decimal(p.previous_price)
                    ),
                    is_active=p.is_active,
                )
                for p in products.products
            ),
            orders=tuple(
                SeedOrder(
                    key=o.key,
                    customer_key=o.customer,
                    status=OrderStatus(o.status),
                    items=tuple(SeedOrderItem(i.product, i.quantity) for i in o.items),
                )
                for o in orders.orders
            ),
        )

    def _parse[T: BaseModel](self, name: str, schema: type[T]) -> T:
        # `from None` everywhere: the original errors carry file content.
        try:
            text = (self._directory / name).read_text(encoding="utf-8-sig")
        except OSError:
            raise SeedDatasetError(f"{name}: the file cannot be read.") from None
        except UnicodeDecodeError:
            raise SeedDatasetError(f"{name}: the file is not UTF-8.") from None
        try:
            document = json.loads(text, object_pairs_hook=_reject_duplicates)
        except json.JSONDecodeError as exc:
            raise SeedDatasetError(
                f"{name}: malformed JSON at line {exc.lineno}, column {exc.colno}."
            ) from None
        except _DuplicateProperty:
            raise SeedDatasetError(f"{name}: an object repeats a property.") from None
        except ValueError, RecursionError:
            raise SeedDatasetError(f"{name}: malformed JSON.") from None
        try:
            return schema.model_validate(document)
        except ValidationError as exc:
            raise SeedDatasetError(f"{name}: {_describe(exc)}") from None


class _DuplicateProperty(ValueError):
    pass


def _reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise _DuplicateProperty
    return result


def _describe(error: ValidationError) -> str:
    """Locations and messages of the first errors, without any input value."""
    details = error.errors(include_input=False, include_url=False)
    shown = "; ".join(
        f"{'.'.join(str(part) for part in d['loc']) or '<root>'}: {d['msg']}"
        for d in details[:5]
    )
    hidden = len(details) - 5
    return f"{shown}; and {hidden} more" if hidden > 0 else shown


def _unique_keys(
    name: str, collection: str, records: Sequence[_Customer | _Product | _Order]
) -> set[str]:
    keys: set[str] = set()
    for index, record in enumerate(records):
        if record.key in keys:
            raise SeedDatasetError(
                f"{name}: {collection}.{index}.key repeats an earlier key."
            )
        keys.add(record.key)
    return keys


def _check_references(
    orders: list[_Order], customer_keys: set[str], product_keys: set[str]
) -> None:
    for index, order in enumerate(orders):
        where = f"orders.json: orders.{index}"
        if order.customer not in customer_keys:
            raise SeedDatasetError(f"{where}.customer matches no customer key.")
        for position, item in enumerate(order.items):
            if item.product not in product_keys:
                raise SeedDatasetError(
                    f"{where}.items.{position}.product matches no product key."
                )
