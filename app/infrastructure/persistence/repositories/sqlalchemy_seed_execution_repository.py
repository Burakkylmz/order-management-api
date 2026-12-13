from sqlalchemy.orm import Session

from app.application.seeding.contracts import SeedExecution, SeedStatus
from app.infrastructure.persistence.mappers.timestamp_mapper import (
    Clock,
    from_storage,
    to_storage,
)
from app.infrastructure.persistence.models import SeedExecutionModel

_MARKER_ID = 1


class SqlAlchemySeedExecutionRepository:
    """The seed marker on the Session of the Unit of Work. It never commits."""

    def __init__(self, session: Session, clock: Clock) -> None:
        self._session = session
        self._clock = clock

    def get(self) -> SeedExecution | None:
        model = self._session.get(SeedExecutionModel, _MARKER_ID)
        if model is None:
            return None
        return SeedExecution(
            status=SeedStatus(model.status),
            dataset_version=model.dataset_version,
            executed_at=from_storage(model.executed_at),
        )

    def add(self, status: SeedStatus, dataset_version: str | None) -> None:
        self._session.add(
            SeedExecutionModel(
                id=_MARKER_ID,
                status=status.value,
                dataset_version=dataset_version,
                executed_at=to_storage(self._clock()),
            )
        )
        self._session.flush()
