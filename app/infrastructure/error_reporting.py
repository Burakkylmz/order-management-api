"""Describe an exception for a log without repeating any submitted value.

Messages of library exceptions can quote configuration values, file content or
database URLs. Only fixed vocabulary is used here: exception type names, SQLite
error names and, for settings, the setting names with pydantic's error types.
The messages are never used, because a validator can put the value into one.
"""

import sqlite3
from collections.abc import Iterator

from pydantic import ValidationError

from app.infrastructure.configuration.settings import DatabaseSettings, Settings

_SETTING_NAMES = frozenset(Settings.model_fields) | frozenset(
    DatabaseSettings.model_fields
)


def error_chain(error: BaseException) -> Iterator[BaseException]:
    """The error and its causes, as a traceback would follow them."""
    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        yield current
        context = None if current.__suppress_context__ else current.__context__
        current = current.__cause__ or context


def _name(error: BaseException) -> str:
    code = ""
    if isinstance(error, sqlite3.Error):
        code = getattr(error, "sqlite_errorname", "")
    return f"{type(error).__name__} ({code})" if code else type(error).__name__


def _location(parts: tuple[int | str, ...]) -> str:
    """Known setting names only; any other part could be a submitted key."""
    names = (str(part) if part in _SETTING_NAMES else "?" for part in parts)
    return ".".join(names) or "<root>"


def describe_error(error: BaseException) -> str:
    """Setting names and error types of a validation error, else the type chain."""
    if not isinstance(error, ValidationError):
        return " <- ".join(_name(item) for item in error_chain(error))
    details = error.errors(include_input=False, include_url=False)
    return "; ".join(f"{_location(d['loc'])}: {d['type']}" for d in details)
