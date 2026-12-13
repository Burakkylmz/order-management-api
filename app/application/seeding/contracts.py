"""Contracts of the database seeding use case."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol

from app.application.contracts.unit_of_work import UnitOfWork
from app.application.exceptions import ApplicationError
from app.application.seeding.dataset import SeedDataset


class SeedingError(ApplicationError):
    """Base class for a failed seeding run."""


class SeedDatasetError(SeedingError):
    """The dataset cannot be read or is not well formed."""


class SeedStatus(StrEnum):
    """Terminal results that are recorded. Either one blocks later seeding.

    A failed or disabled run is never recorded.
    """

    COMPLETED = "COMPLETED"
    SKIPPED_EXISTING_DATA = "SKIPPED_EXISTING_DATA"


@dataclass(frozen=True)
class SeedExecution:
    """The persistent marker. ``dataset_version`` is informational only."""

    status: SeedStatus
    dataset_version: str | None
    executed_at: datetime


class SeedExecutionRepository(Protocol):
    """Persistence of the single seed execution marker. It never commits."""

    def get(self) -> SeedExecution | None: ...

    def add(self, status: SeedStatus, dataset_version: str | None) -> None:
        """Record the marker. A second marker is rejected by the database."""
        ...


class SeedUnitOfWork(UnitOfWork, Protocol):
    """A unit of work that also gives access to the seed execution marker."""

    @property
    def seed_executions(self) -> SeedExecutionRepository: ...


class SeedUnitOfWorkFactory(Protocol):
    def write(self) -> SeedUnitOfWork:
        """A write transaction that holds the write lock before any state is read."""
        ...


class SeedDatasetSource(Protocol):
    def load(self) -> SeedDataset:
        """Return the dataset, or raise :class:`SeedDatasetError`."""
        ...
