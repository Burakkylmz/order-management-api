"""UTC timestamp conversion (DEC-036).

SQLite keeps no time zone, so timestamps are stored as naive UTC values. The
domain and the application only see timezone-aware UTC values.
"""

from collections.abc import Callable
from datetime import UTC, datetime

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def to_storage(value: datetime) -> datetime:
    """Convert an aware timestamp to the naive UTC value that is stored."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware.")
    return value.astimezone(UTC).replace(tzinfo=None)


def from_storage(value: datetime) -> datetime:
    """Convert a stored naive UTC value to an aware UTC timestamp."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
