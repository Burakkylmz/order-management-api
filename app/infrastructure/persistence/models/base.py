from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Stable constraint names keep migrations readable and predictable. Check
# constraints and composite unique constraints are named explicitly.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def timestamp_column() -> Mapped[datetime]:
    """A UTC timestamp column filled by the database on insert (DEC-036).

    Which operations change ``updated_at`` is not approved yet (Q10), so no
    automatic update rule exists.
    """
    return mapped_column(
        DateTime(timezone=True), server_default=func.current_timestamp()
    )
