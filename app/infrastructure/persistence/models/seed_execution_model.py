from datetime import datetime

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.application.seeding.contracts import SeedStatus
from app.infrastructure.persistence.models.base import Base, timestamp_column

_STATUS_VALUES = ", ".join(f"'{status.value}'" for status in SeedStatus)
# A dataset version is recorded exactly when a dataset was applied.
_VERSION_RULE = (
    f"(status = '{SeedStatus.COMPLETED.value}') = (dataset_version IS NOT NULL)"
)


class SeedExecutionModel(Base):
    """The one-row marker that records that seeding was decided."""

    __tablename__ = "seed_executions"
    __table_args__ = (
        CheckConstraint("id = 1", name="singleton"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="status_valid"),
        CheckConstraint(_VERSION_RULE, name="version_matches_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    status: Mapped[str] = mapped_column(String(30))
    dataset_version: Mapped[str | None] = mapped_column(String(20))
    executed_at: Mapped[datetime] = timestamp_column()
