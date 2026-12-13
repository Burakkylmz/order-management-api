"""Seed an empty database atomically through the existing application services."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum

from app.application.contracts.unit_of_work import UnitOfWork, UnitOfWorkFactory
from app.application.seeding.contracts import (
    SeedDatasetSource,
    SeedingError,
    SeedStatus,
    SeedUnitOfWorkFactory,
)
from app.application.seeding.dataset import SeedDataset
from app.application.seeding.joining_unit_of_work import JoiningUnitOfWorkFactory
from app.application.services.customer_service import CustomerService
from app.application.services.order_service import OrderService
from app.application.services.product_service import ProductService
from app.domain.enums import OrderStatus

logger = logging.getLogger(__name__)


class SeedOutcome(StrEnum):
    COMPLETED = "COMPLETED"
    SKIPPED_EXISTING_DATA = "SKIPPED_EXISTING_DATA"
    ALREADY_RECORDED = "ALREADY_RECORDED"


class SeedRecordError(SeedingError):
    """A dataset record was rejected. The cause carries the reason."""

    def __init__(self, kind: str, key: str) -> None:
        super().__init__(f"Seeding failed at {kind} '{key}'.")


class DatabaseSeeder:
    """Seeds the database once.

    One write transaction covers the decision, the records and the marker. The
    marker and the existing data are read after the write lock is taken, so two
    concurrent runs cannot both seed. The dataset is read only when it is needed.
    """

    def __init__(
        self, uow_factory: SeedUnitOfWorkFactory, source: SeedDatasetSource
    ) -> None:
        self._uow_factory = uow_factory
        self._source = source

    def run(self) -> SeedOutcome:
        with self._uow_factory.write() as uow:
            marker = uow.seed_executions.get()
            if marker is not None:
                logger.info(
                    "Seeding is already recorded (status=%s); skipping.", marker.status
                )
                return SeedOutcome.ALREADY_RECORDED

            if _has_business_records(uow):
                uow.seed_executions.add(SeedStatus.SKIPPED_EXISTING_DATA, None)
                uow.commit()
                logger.warning("Existing business records found; seeding skipped.")
                return SeedOutcome.SKIPPED_EXISTING_DATA

            dataset = self._source.load()
            # Leaving this block raises if any joined operation failed.
            with JoiningUnitOfWorkFactory(uow) as joined:
                _create_records(dataset, joined)
            uow.seed_executions.add(SeedStatus.COMPLETED, dataset.version)
            uow.commit()

        logger.info(
            "Database seeding completed: %d customers, %d products, %d orders, "
            "%d order items.",
            len(dataset.customers),
            len(dataset.products),
            len(dataset.orders),
            sum(len(order.items) for order in dataset.orders),
        )
        return SeedOutcome.COMPLETED


def _has_business_records(uow: UnitOfWork) -> bool:
    """Order items cannot exist without an order, so three checks are enough."""
    return bool(
        uow.customers.list(limit=1)
        or uow.products.list(limit=1)
        or uow.orders.list(limit=1)
    )


@contextmanager
def _record(kind: str, key: str) -> Iterator[None]:
    """Name the failing record. The error is never swallowed."""
    try:
        yield
    except Exception as exc:
        raise SeedRecordError(kind, key) from exc


def _create_records(dataset: SeedDataset, uow_factory: UnitOfWorkFactory) -> None:
    customers = CustomerService(uow_factory)
    products = ProductService(uow_factory)
    orders = OrderService(uow_factory)

    customer_ids: dict[str, int] = {}
    for customer in dataset.customers:
        with _record("customer", customer.key):
            customer_ids[customer.key] = customers.create_customer(
                customer.first_name, customer.last_name, customer.email
            ).id

    # Every product starts active, at the price its order items must capture.
    product_ids: dict[str, int] = {}
    for product in dataset.products:
        with _record("product", product.key):
            initial_price = (
                product.price
                if product.previous_price is None
                else product.previous_price
            )
            product_ids[product.key] = products.create_product(
                product.name, initial_price, description=product.description
            ).id

    order_ids: dict[str, int] = {}
    for order in dataset.orders:
        with _record("order", order.key):
            order_ids[order.key] = orders.create_order(
                customer_ids[order.customer_key]
            ).id
            for item in order.items:
                orders.add_item(
                    order_ids[order.key],
                    product_ids[item.product_key],
                    item.quantity,
                )

    for order in dataset.orders:
        if order.status is OrderStatus.CONFIRMED:
            with _record("order", order.key):
                orders.confirm_order(order_ids[order.key])

    for product in dataset.products:
        if product.previous_price is not None:
            with _record("product", product.key):
                products.update_product(
                    product_ids[product.key],
                    product.name,
                    product.price,
                    description=product.description,
                )

    for product in dataset.products:
        if not product.is_active:
            with _record("product", product.key):
                products.set_availability(product_ids[product.key], False)
